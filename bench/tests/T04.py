"""T04: HTTP con k6 (50 VU) y latencia MQTT pub→recepción con QoS 0/1 y TLS.
El MQTT corre entre namespaces (el tráfico cruza el datapath de OVS)."""
import json
import os
import statistics
import subprocess

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
K6_JS = os.path.join(ROOT, "bench/k6/T04_http.js")
SENDTOOLS = os.path.join(ROOT, "bench/tests/sendtools.py")
COND_MQTT = [("qos0", False), ("qos0", True), ("qos1", False), ("qos1", True)]


def run(ctx):
    http_vu = ctx.perfil("http_vu", 50)
    http_s = ctx.perfil("http_s", 20)
    http_ramp = ctx.perfil("http_ramp_s", 5)
    mqtt_s = ctx.perfil("mqtt_s", 15)
    mqtt_mps = ctx.perfil("mqtt_mps", 10)

    # HTTP con k6 (desde el host: mide la latencia del servicio; T03 cubre el datapath)
    cond = "http"
    ctx.condicion_actual = cond
    ctx.warmup()
    _k6(ctx, http_vu, 5, cond)  # calentamiento corto, warmup=1
    ctx.medir()
    out = _k6(ctx, http_vu, http_s, cond, ramp=http_ramp, marcar_warmup=False)
    res = json.loads(out) if out.strip().startswith("{") else {}
    if res:
        p95 = res["metrics"]["http_req_duration"]["percentile(95)"]
        tasa_err = res["metrics"]["http_req_failed"]["value"] * 100 if "http_req_failed" in res["metrics"] else 0.0
        ctx.metrica("http_p95", round(p95, 2), "ms")
        ctx.metrica("http_tasa_error", round(tasa_err, 3), "%")

    # MQTT entre namespaces, condiciones barajadas
    for qos, tls in ctx.condiciones(COND_MQTT):
        cond = f"mqtt|{qos}|{'tls' if tls else 'sin_tls'}"
        ctx.condicion_actual = cond
        ctx.warmup()
        _mqtt_ventana(ctx, qos, tls, 3, mqtt_mps, cond)
        ctx.medir()
        _mqtt_ventana(ctx, qos, tls, mqtt_s, mqtt_mps, cond)


def _k6(ctx, vus, dur, cond, ramp=0, marcar_warmup=True):
    """Ejecuta k6 en Docker (net=host) y devuelve su resumen JSON."""
    opciones = json.dumps({"vus": vus, "duration": f"{dur}s",
                           "rampUp": f"{ramp}s" if ramp else "0s",
                           "summaryTrendStats": ["avg", "p(95)", "p(99)"]})
    out = ctx.sh(["docker", "run", "--rm", "--net=host", "-v",
                  os.path.join(ROOT, "bench/k6:/k6"),
                  "-e", f"OPCIONES={opciones}",
                  "grafana/k6:latest", "run", "--summary-export=/dev/stdout", "/k6/T04_http.js"],
                 timeout=dur + 60, check=False)
    # el summary-export imprime JSON al final; el resto va a stderr
    json_out = ""
    for bloque in (out or "").split("}\n"):
        if bloque.strip().startswith("{"):
            json_out = bloque + "}"
    if not json_out:
        json_out = "{}"
    # extraer métricas del resumen textual si summary-export falla
    if json_out == "{}":
        return "{}"
    return json_out


def _mqtt_ventana(ctx, qos, tls, dur, mps, cond):
    tema = f"t04/{cond.replace('|', '/')}"
    suscriptor = subprocess.Popen(
        ["sudo", "-E", "ip", "netns", "exec", "lab-dev01",
         os.path.join(ROOT, ".venv/bin/python"), SENDTOOLS, "mqtt-sub",
         "--tema", tema, "--duracion", str(dur + 2), "--tls"] if tls else
        ["sudo", "-E", "ip", "netns", "exec", "lab-dev01",
         os.path.join(ROOT, ".venv/bin/python"), SENDTOOLS, "mqtt-sub",
         "--tema", tema, "--duracion", str(dur + 2)],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    import time
    time.sleep(0.6)
    ctx.netns_exec("lab-dev00" if False else "dev00",
                   ["python3", SENDTOOLS, "mqtt-pub", "--tema", tema,
                    "--mps", str(mps), "--duracion", str(dur),
                    "--qos", "1" if qos == "qos1" else "0"] +
                   (["--tls"] if tls else []),
                   timeout=dur + 30, check=False)
    out, _ = suscriptor.communicate(timeout=dur + 20)
    lat = []
    for linea in (out or "").splitlines():
        try:
            f = json.loads(linea)
            if "lat_ms" in f:
                lat.append(f["lat_ms"])
        except Exception:
            continue
    if lat:
        ctx.metrica("mqtt_lat_p50", round(statistics.median(lat), 3), "ms")
        ctx.metrica("mqtt_lat_p95", round(sorted(lat)[min(len(lat) - 1, int(len(lat) * 0.95))], 3), "ms")
        ctx.raw("mqtt_lat", [{"lat_ms": v} for v in lat])


def evaluar(ctx):
    v = {}
    p95 = [r["valor"] for r in ctx.rows if r["metrica"] == "http_p95" and r["estado"] == "ok" and r["warmup"] == 0]
    if p95:
        import statistics
        med = statistics.median(p95)
        v["http_p95 mediana ≤ 200 ms (propuesto)"] = True if med <= 200 else f"mediana={med}"
    for cond in {r["condicion"] for r in ctx.rows if r["metrica"] == "mqtt_lat_p95"}:
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == "mqtt_lat_p95"
                and r["condicion"] == cond and r["estado"] == "ok" and r["warmup"] == 0]
        if vals:
            import statistics
            med = statistics.median(vals)
            umbral = 80 if "qos1" in cond else 50
            v[f"mqtt_lat_p95 mediana ≤ {umbral} ms en {cond} (propuesto)"] = \
                True if med <= umbral else f"mediana={med:.1f}"
    return v
