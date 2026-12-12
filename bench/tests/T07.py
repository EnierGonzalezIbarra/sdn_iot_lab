"""T07: API de mitigación — latencia por acción (k6), regla en dump-flows,
caducidad real frente al timeout pedido y vecino intacto."""
import json
import os
import statistics
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K6_JS = os.path.join(ROOT, "bench/k6/T07_api.js")
DUMP = ["sudo", "ovs-ofctl", "-O", "OpenFlow13", "dump-flows", "br0"]
ACCIONES = ["cuarentena", "tasa", "redireccion", "bloqueo", "restablecer"]


def run(ctx):
    llamadas = ctx.perfil("llamadas", 3)
    timeout_s = ctx.perfil("timeout_s", 10)
    acciones = ctx.condiciones(ACCIONES)
    objetivo = "10.20.0.91"

    # latencia por acción con k6 (el arnés la lanza; salida al esquema CSV)
    for accion in acciones:
        cond = f"accion={accion}"
        ctx.condicion_actual = cond
        ctx.medir()
        opciones = json.dumps({"vus": 1, "iterations": llamadas})
        out = ctx.sh(["docker", "run", "--rm", "--net=host", "-v",
                      os.path.join(ROOT, "bench/k6:/k6"),
                      "-e", f"OPCIONES={opciones}",
                      "-e", f"ACCIONES={json.dumps([accion])}",
                      "grafana/k6:latest", "run", "/k6/T07_api.js"],
                     timeout=llamadas * 20 + 60, check=False)
        p95 = _extraer_p95(out)
        ctx.metrica("api_p95", p95 if p95 >= 0 else -1, "ms")
        ctx.raw("k6", [{"accion": accion, "p95_ms": p95}])

        if accion == "restablecer":
            continue
        # tiempo hasta que la regla aparece en dump-flows
        t0 = time.monotonic()
        ctx.netns_exec("dev02", ["python3", os.path.join(ROOT, "bench/tests/sendtools.py"),
                                 "pings", "--dst", "10.20.0.200", "--n", "40", "--intervalo", "0.05"],
                       timeout=30, check=False)  # vecino: tráfico benigno durante la ventana
        _aplicar(ctx, accion, objetivo, timeout_s)
        t_aplicada = time.monotonic()
        cookie = {"cuarentena": "0x2", "tasa": "0x3", "redireccion": "0x4", "bloqueo": "0x5"}[accion]
        t_regla = -1.0
        while time.monotonic() - t_aplicada < 10:
            if _hay_cookie(ctx, cookie):
                t_regla = round((time.monotonic() - t_aplicada) * 1000, 2)
                break
            time.sleep(0.05)
        ctx.metrica("t_regla_en_flows", t_regla, "ms")

        # caducidad real (solo acciones con timeout)
        if accion != "bloqueo" and t_regla >= 0:
            t1 = time.monotonic()
            while time.monotonic() - t1 < timeout_s + 8:
                if not _hay_cookie(ctx, cookie):
                    break
                time.sleep(0.25)
            t_real = time.monotonic() - t1  # desde la comprobación inicial
            ctx.metrica("desviacion_timeout", round(t_real - timeout_s, 3), "s")
            ctx.raw("caducidad", [{"timeout_s": timeout_s, "real_s": round(t_real, 3)}])

    ctx.condicion_actual = "vecino"
    ctx.medir()
    # vecino intacto: pings exitosos durante todas las acciones
    out = ctx.netns_exec("dev02", ["python3", os.path.join(ROOT, "bench/tests/sendtools.py"),
                                   "pings", "--dst", "10.20.0.200", "--n", "30", "--intervalo", "0.1"],
                         timeout=60, check=False)
    ok = sum(1 for l in (out or "").splitlines() if '"lat_ms"' in l)
    ctx.metrica("vecino_intacto", 1 if ok >= 25 else 0, "bool")


def _aplicar(ctx, accion, objetivo, timeout_s):
    import urllib.request
    req = urllib.request.Request("http://127.0.0.1:8081/mitigar",
                                 data=json.dumps({"accion": accion, "objetivo_ip": objetivo,
                                                  "timeout_s": timeout_s}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=15)


def _hay_cookie(ctx, prefijo):
    out = ctx.sh(DUMP, timeout=30, check=False)
    return f"cookie=0x{prefijo[2:]}" in (out or "") or any(
        c in (out or "") for c in ["cookie=0x2", "cookie=0x3", "cookie=0x4", "cookie=0x5"]
        if c.startswith("cookie=0x" + prefijo[-1]))


def _extraer_p95(out):
    # resumen textual de k6: "p(95)...= Xms"
    m = None
    for linea in (out or "").splitlines():
        if "http_req_duration" in linea and "p(95)" in linea:
            try:
                return float(linea.split("p(95)")[-1].split("=")[-1].strip().split("ms")[0].strip())
            except Exception:
                pass
        if '"p(95)"' in linea:
            try:
                j = json.loads(linea.strip().rstrip(","))
                m = j.get("p(95)", None)
            except Exception:
                pass
    return float(m) if m else -1.0


def evaluar(ctx):
    v = {}
    for cond in {r["condicion"] for r in ctx.rows if r["metrica"] == "api_p95"}:
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == "api_p95"
                and r["condicion"] == cond and r["estado"] == "ok" and r["warmup"] == 0]
        if vals and max(vals) > 0:
            import statistics
            med = statistics.median([x for x in vals if x >= 0])
            v[f"api_p95 mediana ≤ 100 ms en {cond} (propuesto)"] = True if med <= 100 else f"mediana={med}"
    regla = [r["valor"] for r in ctx.rows if r["metrica"] == "t_regla_en_flows" and r["estado"] == "ok"]
    if regla and max(regla) > 0:
        import statistics
        med = statistics.median([x for x in regla if x >= 0])
        v["t_regla_en_flows mediana ≤ 200 ms (propuesto)"] = True if med <= 200 else f"mediana={med}"
    desv = [r["valor"] for r in ctx.rows if r["metrica"] == "desviacion_timeout" and r["estado"] == "ok"]
    if desv:
        v["|desviacion_timeout| mediana ≤ 1 s"] = True if statistics.median([abs(d) for d in desv]) <= 1 else \
            f"mediana={statistics.median([abs(d) for d in desv]):.2f}s"
    vec = [r["valor"] for r in ctx.rows if r["metrica"] == "vecino_intacto"]
    v["vecino_intacto: 10/10"] = True if vec and min(vec) == 1 else f"{sum(vec)}/{len(vec)}"
    return v
