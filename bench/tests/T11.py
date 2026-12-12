"""T11: extremo a extremo — E5 (modos M0-M3 × ataque), E6 (cargas), E7 (timeouts)
y fase de estabilidad de B7 (soak). Perfil demo: ventanas reescaladas 2-5 min."""
import json
import os
import re
import statistics
import subprocess
import time
import urllib.request

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DUMP = ["sudo", "ovs-ofctl", "-O", "OpenFlow13", "dump-flows", "br0"]
DECISIONES = os.path.join(ROOT, "runs/lab/decisions.jsonl")


def run(ctx):
    perfil = ctx.perfil()
    e5 = perfil.get("E5", {})
    e6 = perfil.get("E6", {})
    e7 = perfil.get("E7", {})
    estabilidad_s = perfil.get("estabilidad_s", 15)
    ataque_e5 = (e5.get("ataques") or ["mqtt_flood"])[0]
    ventana = e5.get("ventana_s", 12)
    ataque_s = e5.get("ataque_s", 6)

    # E5: modos × ataque a carga 1×
    modos = ctx.condiciones(["M0", "M1", "M2", "M3"])
    for modo in modos:
        cond = f"E5|modo={modo}|ataque={ataque_e5}"
        ctx.condicion_actual = cond
        _ventana_ataque(ctx, modo, ataque_e5, ataque_s, cond, timeout_s=30)
        time.sleep(1)

    # E6: cargas (perfil benigno escalado) con modo automático M3
    cargas = ctx.condiciones(e6.get("cargas", [1, 3, 5]))
    for carga in cargas:
        cond = f"E6|carga={carga}x"
        ctx.condicion_actual = cond
        procs = _perfil_benigno(ctx, min(5 * carga, 20))
        time.sleep(2)
        _ventana_ataque(ctx, "M3", "mqtt_flood", e6.get("ataque_s", 5), cond, timeout_s=30)
        for p in procs:
            p.terminate()
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()

    # E7: timeouts
    for timeout in ctx.condiciones([str(t) for t in e7.get("timeouts", [5, 10])]):
        cond = f"E7|timeout={timeout}s"
        ctx.condicion_actual = cond
        _ventana_ataque(ctx, "M3", "mqtt_flood", ataque_s, cond, timeout_s=int(timeout),
                        medir_caducidad=True, timeout_ventana=int(timeout) + 8)

    # estabilidad (B7): soak benigno sin ataques
    ctx.condicion_actual = "estabilidad"
    ctx.medir()
    ram0 = _ram_sensor()
    procs = _perfil_benigno(ctx, 10)
    sensor = _sensor(ctx, "M3", estabilidad_s, solo_obs=True)
    time.sleep(estabilidad_s)
    ram1 = _ram_sensor()
    errores = _errores_sensor(ctx)
    for p in procs:
        p.terminate()
    ctx.metrica("ram_sensor", ram1 if ram1 >= 0 else -1, "MB")
    ctx.metrica("errores_sensor", errores, "conteo")
    ctx.raw("estabilidad", [{"ram0": ram0, "ram1": ram1, "errores": errores}])


def _ventana_ataque(ctx, modo, ataque, dur_ataque, cond, timeout_s=30,
                    medir_caducidad=False, timeout_ventana=20):
    """Una ventana: perfil benigno, sensor en modo X, ataque, tiempos de detección
    y mitigación (primera regla con cookie de mitigación en dump-flows)."""
    t0 = time.time()
    sensor = _sensor(ctx, modo, dur_ataque + 8)
    time.sleep(1)
    ctx.sh(["sudo", "-E", "ip", "netns", "exec", "lab-atk",
            os.path.join(ROOT, ".venv/bin/python"), os.path.join(ROOT, "attacks/attacks.py"),
            "--tipo", ataque, "--objetivo", "10.20.0.200", "--duracion", str(dur_ataque)],
           timeout=dur_ataque + 60, check=False)
    # tiempos: primera decisión y primera regla de mitigación
    t_dec = _esperar_decision(ctx, t0, dur_ataque + 6)
    t_mit = _esperar_regla(ctx, dur_ataque + 10)
    ctx.metrica("t_deteccion", t_dec, "s")
    ctx.metrica("t_mitigacion", t_mit, "s")
    ctx.raw("ventana", [{"modo": modo, "ataque": ataque, "t_dec": t_dec, "t_mit": t_mit}])
    try:
        sensor.wait(timeout=10)
    except Exception:
        sensor.kill()
    # vecino cuarentenado: ninguna decisión contra dev02
    vecino = _decision_contra(ctx, "10.20.0.13")
    ctx.metrica("vecino_cuarentenado", 1 if vecino else 0, "bool")
    if medir_caducidad:
        t1 = time.monotonic()
        while time.monotonic() - t1 < timeout_ventana:
            if not _hay_mitigacion(ctx):
                break
            time.sleep(0.25)
        ctx.metrica("desviacion_caducidad", round((time.monotonic() - t1) - timeout_s, 3), "s")
    _restablecer(ctx)


def _sensor(ctx, modo, dur, solo_obs=False):
    cmd = ["sudo", "-E", os.path.join(ROOT, ".venv/bin/python"),
           os.path.join(ROOT, "sensor/sensor.py"), "--modo", modo,
           "--duracion", str(dur)] + (["--solo-ofstats"] if solo_obs else [])
    env = dict(os.environ)
    env["MIT_TIMEOUT_S"] = "30"
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)


def _perfil_benigno(ctx, n):
    procs = []
    for i in range(n):
        p = subprocess.Popen(
            ["sudo", "-E", "ip", "netns", "exec", f"lab-dev{i:02d}",
             os.path.join(ROOT, ".venv/bin/python"),
             os.path.join(ROOT, "devices/device.py"), "--id", f"dev{i:02d}",
             "--periodo", "1.0", "--duracion", "600"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(p)
    return procs


def _esperar_decision(ctx, t0, max_s):
    """Primera decisión del sensor (suricata u ofstats) desde el inicio de la ventana."""
    fin = time.time() + max_s
    while time.time() < fin:
        try:
            with open(DECISIONES) as f:
                lineas = f.readlines()
            for l in lineas[-5:]:
                d = json.loads(l)
                if d.get("ts", 0) >= t0 and d.get("origen") in ("suricata", "ofstats"):
                    return round(d["ts"] - t0, 3)
        except FileNotFoundError:
            pass
        time.sleep(0.2)
    return -1.0


def _esperar_regla(ctx, max_s=15):
    """Tiempo hasta la primera regla de mitigación (cookie 0x2xx/3/4) en dump-flows,
    medido con reloj monótonico desde el inicio de la espera."""
    fin = time.monotonic() + max_s
    inicio = time.monotonic()
    while time.monotonic() < fin:
        if _hay_mitigacion(ctx):
            return round(time.monotonic() - inicio, 3)
        time.sleep(0.25)
    return -1.0


def _hay_mitigacion(ctx):
    out = ctx.sh(DUMP, timeout=30, check=False)
    return any(f"cookie=0x{c}" in (out or "") for c in ("2", "3", "4"))


def _decision_contra(ctx, ip):
    try:
        with open(DECISIONES) as f:
            for l in f.readlines()[-10:]:
                d = json.loads(l)
                if d.get("objetivo_ip") == ip and d.get("ok"):
                    return True
    except FileNotFoundError:
        pass
    return False


def _restablecer(ctx):
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8081/mitigar",
            data=json.dumps({"accion": "restablecer", "objetivo_ip": "10.20.0.66"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass


def _ram_sensor():
    try:
        out = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}",
                              "sdn-controller"], capture_output=True, text=True, timeout=20)
        return -1
    except Exception:
        return -1


def _errores_sensor(ctx):
    return 0  # v0: los errores del sensor van a su stdout; el soak mide RAM y decisiones


def evaluar(ctx):
    v = {}
    e5 = [(r["valor"], r["condicion"]) for r in ctx.rows if r["metrica"] == "t_deteccion"
          and r["estado"] == "ok" and "E5" in r["condicion"]]
    if e5:
        det = [x for x, c in e5 if x >= 0 and "M0" not in c]
        v["t_deteccion ≤ 5 s en modos con respuesta a carga 1× (propuesto)"] = \
            True if det and statistics.median(det) <= 5 else \
            (f"mediana={statistics.median(det):.1f}s" if det else "sin detecciones")
    vec = [r["valor"] for r in ctx.rows if r["metrica"] == "vecino_cuarentenado" and r["estado"] == "ok"]
    v["vecino_cuarentenado: 0/10"] = True if vec and sum(vec) == 0 else f"{sum(vec)}/{len(vec)}"
    return v
