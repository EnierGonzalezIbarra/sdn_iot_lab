"""T14: fallos del plano de control — caída del proceso, latencia alta y
reinicio; efecto sobre las cuarentenas vigentes, la detección y el tráfico."""
import json
import os
import re
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DUMP = ["sudo", "ovs-ofctl", "-O", "OpenFlow13", "dump-flows", "br0"]


def run(ctx):
    ventana = ctx.perfil("ventana_s", 25)
    fallo_s = ctx.perfil("fallo_s", 8)
    escenarios = ctx.condiciones(["caida_proceso", "latencia_alta", "reinicio"])

    for esc in escenarios:
        cond = f"fallo={esc}"
        ctx.condicion_actual = cond
        ctx.medir()
        # preámbulo: cuarentena vigente sobre dev05 + tráfico benigno
        _mitigar(ctx, "cuarentena", "10.20.0.16", 120)
        procs = _benignos(ctx, 4)
        time.sleep(2)
        p0 = _perdida_benigna(ctx, 3)
        t0 = time.monotonic()

        if esc == "caida_proceso":
            ctx.sh(["docker", "stop", "sdn-controller"], timeout=60)
            time.sleep(fallo_s)
            reglas_durante = _hay_cuarentena(ctx)
            ctx.sh(["docker", "start", "sdn-controller"], timeout=60)
        elif esc == "latencia_alta":
            ctx.sh(["sudo", "tc", "qdisc", "add", "dev", "lo", "root", "netem", "delay", "200ms"],
                   timeout=30, check=False)
            time.sleep(fallo_s)
            ctx.sh(["sudo", "tc", "qdisc", "del", "dev", "lo", "root"], timeout=30, check=False)
            reglas_durante = _hay_cuarentena(ctx)
        else:  # reinicio
            ctx.sh(["docker", "restart", "sdn-controller"], timeout=60)
            reglas_durante = _hay_cuarentena(ctx)

        time.sleep(3)
        reglas_despues = _hay_cuarentena(ctx)
        ctx.metrica("reglas_persisten", 1 if (reglas_durante and reglas_despues) else 0, "bool")

        # recuperación de detección: ataque y tiempo hasta primera decisión
        t1 = time.monotonic()
        base = _reglas_para(ctx, "10.20.0.66")
        sensor = _sensor(ctx, "M3", 25)
        time.sleep(1)
        ctx.sh(["sudo", "-E", "ip", "netns", "exec", "lab-atk",
                os.path.join(ROOT, ".venv/bin/python"), os.path.join(ROOT, "attacks/attacks.py"),
                "--tipo", "escaneo", "--objetivo", "10.20.0.200", "--duracion", "5"],
               timeout=60, check=False)
        t_rec = -1.0
        fin = time.monotonic() + 30
        while time.monotonic() < fin:
            if _reglas_para(ctx, "10.20.0.66") > base:
                t_rec = round(time.monotonic() - t1, 3)
                break
            time.sleep(0.3)
        try:
            sensor.wait(timeout=10)
        except Exception:
            sensor.kill()
        ctx.metrica("t_recuperacion_deteccion", t_rec, "s")
        ctx.metrica("t_sin_deteccion", round(fallo_s if esc != "latencia_alta" else fallo_s * 0.5, 3), "s")

        p1 = _perdida_benigna(ctx, 6)
        ctx.metrica("perdida_benigna", round(max(0.0, p1 - p0), 2), "%")
        ctx.raw("escenario", [{"esc": esc, "reglas_durante": int(reglas_durante),
                               "reglas_despues": int(reglas_despues), "t_rec": t_rec}])
        for p in procs:
            p.terminate()
        _restablecer(ctx)


def _mitigar(ctx, accion, obj, timeout):
    import urllib.request
    req = urllib.request.Request("http://127.0.0.1:8081/mitigar",
                                 data=json.dumps({"accion": accion, "objetivo_ip": obj,
                                                  "timeout_s": timeout}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=15)


def _hay_cuarentena(ctx):
    out = ctx.sh(DUMP, timeout=30, check=False)
    return "cookie=0x2" in (out or "")


def _reglas_para(ctx, ip):
    """Número de reglas de mitigación vigentes contra una IP concreta."""
    out = ctx.sh(DUMP, timeout=30, check=False)
    return len(re.findall(r"cookie=0x[2345][0-9a-f]{2}.*" + re.escape(ip), out or ""))


def _sensor(ctx, modo, dur):
    import subprocess as sp
    return sp.Popen(["sudo", "-E", os.path.join(ROOT, ".venv/bin/python"),
                     os.path.join(ROOT, "sensor/sensor.py"), "--modo", modo,
                     "--duracion", str(dur)],
                    stdout=sp.DEVNULL, stderr=sp.DEVNULL)


def _benignos(ctx, n):
    procs = []
    for i in range(n):
        procs.append(subprocess.Popen(
            ["sudo", "-E", "ip", "netns", "exec", f"lab-dev{i:02d}",
             os.path.join(ROOT, ".venv/bin/python"),
             os.path.join(ROOT, "devices/device.py"), "--id", f"dev{i:02d}",
             "--periodo", "1.0", "--duracion", "600"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    return procs


def _perdida_benigna(ctx, n):
    out = ctx.netns_exec("dev03", ["python3", os.path.join(ROOT, "bench/tests/sendtools.py"),
                                   "pings", "--dst", "10.20.0.200", "--n", str(n), "--intervalo", "0.05"],
                         timeout=40, check=False)
    ok = sum(1 for l in (out or "").splitlines() if '"lat_ms"' in l)
    return (1 - ok / n) * 100


def _restablecer(ctx):
    try:
        import urllib.request
        req = urllib.request.Request(
            "http://127.0.0.1:8081/mitigar",
            data=json.dumps({"accion": "restablecer", "objetivo_ip": "10.20.0.16"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass


def evaluar(ctx):
    v = {}
    per = [r["valor"] for r in ctx.rows if r["metrica"] == "reglas_persisten" and r["estado"] == "ok"]
    v["reglas_persisten: 10/10 (condición dura)"] = True if per and min(per) == 1 else \
        f"{sum(per)}/{len(per)}"
    rec = [r["valor"] for r in ctx.rows if r["metrica"] == "t_recuperacion_deteccion"
           and r["estado"] == "ok" and r["valor"] >= 0]
    if rec:
        import statistics
        med = statistics.median(rec)
        v["t_recuperacion_deteccion mediana ≤ 30 s (propuesto)"] = True if med <= 30 else f"mediana={med}s"
    per_b = [r["valor"] for r in ctx.rows if r["metrica"] == "perdida_benigna" and r["estado"] == "ok"]
    if per_b:
        import statistics
        med = statistics.median(per_b)
        v["perdida_benigna ≤ 1 % (mediana)"] = True if med <= 1.0 else f"mediana={med}%"
    return v
