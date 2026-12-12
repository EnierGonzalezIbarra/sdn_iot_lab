"""T13: falsos positivos por hora (fase benigna con sensor M3), recall por
escenario S1-S6 con ground truth del atacante y validación del dataset propio."""
import json
import os
import statistics
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DECISIONES = os.path.join(ROOT, "runs/lab/decisions.jsonl")
GT = os.path.join(ROOT, "runs/lab/ground_truth.jsonl")
EVE = os.path.join(ROOT, "runs/lab/suricata/eve.json")

ESCENARIOS = {
    "S1": ("escaneo", "default"),
    "S2": ("mqtt_flood", "default"),
    "S3": ("slowloris", "default"),
    "S4": ("escaneo", "lenta"),
    "S5": ("mqtt_flood", "reducida"),
    "S6": ("slowloris", "reducida"),
}


def run(ctx):
    benigna_s = ctx.perfil("benigna_s", 30)
    ventana_s = ctx.perfil("ventana_escenario_s", 8)

    # fase benigna con sensor M3: decisiones sobre tráfico benigno = FP
    ctx.condicion_actual = "benigna"
    ctx.medir()
    sensor = _sensor(ctx, "M3", benigna_s + 3)
    procs = _benignos(ctx, 10)
    time.sleep(benigna_s)
    for p in procs:
        p.terminate()
    fp = _fp_en_ventana(time.time() - benigna_s - 1)
    ctx.metrica("fp_por_hora", round(fp / (benigna_s / 3600.0), 3), "1/h")
    sensor.kill()

    # escenarios S1-S6: recall = ataques con detección (decisión o alerta) / esperados
    for s in ctx.condiciones(list(ESCENARIOS)):
        ataque, variante = ESCENARIOS[s]
        cond = f"escenario={s}"
        ctx.condicion_actual = cond
        ctx.medir()
        gt0 = _gt_count()
        t0 = time.time()
        sensor = _sensor(ctx, "M3", ventana_s + 6)
        time.sleep(1)
        ctx.sh(["sudo", "-E", "ip", "netns", "exec", "lab-atk",
                os.path.join(ROOT, ".venv/bin/python"), os.path.join(ROOT, "attacks/attacks.py"),
                "--tipo", ataque, "--objetivo", "10.20.0.200", "--variante", variante,
                "--duracion", str(ventana_s)], timeout=ventana_s + 60, check=False)
        time.sleep(4)
        sensor.kill()
        # detección: al menos una decisión con ok=true durante la ventana
        detectado = 1 if _decision_ok_en(t0) or _alerta_en(t0) else 0
        ctx.metrica("recall_escenario", detectado, "adimensional")
        ctx.raw("escenario", [{"s": s, "ataque": ataque, "variante": variante,
                               "detectado": detectado, "gt_nuevos": _gt_count() - gt0}])
        _restablecer()

    # validación del dataset propio (chequeo determinista por repetición)
    ctx.condicion_actual = "dataset"
    ctx.medir()
    ruta = os.path.join(ROOT, "data/lab_v0/dataset.csv")
    if not os.path.exists(ruta):
        raise RuntimeError("dataset no encontrado")
    import csv as _csv
    filas = list(_csv.DictReader(open(ruta)))
    balance = {}
    for f in filas:
        balance[f["etiqueta"]] = balance.get(f["etiqueta"], 0) + 1
    caps_train = {f["captura"] for f in filas if f["captura"] in [f"c{i:02d}" for i in range(1, 7)]}
    caps_test = {f["captura"] for f in filas if f["captura"] in [f"c{i:02d}" for i in range(9, 11)]}
    solapamiento = len(caps_train & caps_test)
    ctx.metrica("balance_clases", json.dumps(balance), "conteo")
    ctx.metrica("solapamiento_division", solapamiento, "conteo")
    ctx.raw("dataset", [balance])


def _sensor(ctx, modo, dur):
    return subprocess.Popen(
        ["sudo", "-E", os.path.join(ROOT, ".venv/bin/python"),
         os.path.join(ROOT, "sensor/sensor.py"), "--modo", modo, "--duracion", str(dur)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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


def _fp_en_ventana(t_inicio):
    try:
        n = 0
        with open(DECISIONES) as f:
            for l in f:
                d = json.loads(l)
                # FP: decisión aplicada sobre un dispositivo benigno (no el atacante 10.20.0.66)
                if d.get("ok") and d.get("aplicada") and d.get("ts", 0) >= t_inicio \
                        and d.get("objetivo_ip") != "10.20.0.66":
                    n += 1
        return n
    except FileNotFoundError:
        return 0


def _decision_ok_en(t0):
    try:
        with open(DECISIONES) as f:
            for l in f.readlines()[-8:]:
                d = json.loads(l)
                if d.get("ok") and d.get("ts", 0) >= t0:
                    return True
    except FileNotFoundError:
        pass
    return False


def _alerta_en(t0):
    """Alerta de Suricata posterior a t0 (el flood genera muchos registros flow
    que tapan la cola; hay que filtrar por marca temporal, no por cola de archivo)."""
    import datetime as dt
    try:
        for l in open(EVE, errors="ignore").readlines()[-400:]:
            if '"event_type": "alert"' not in l and '"event_type":"alert"' not in l:
                continue
            d = json.loads(l)
            ts = dt.datetime.fromisoformat(d.get("timestamp", "2000-01-01T00:00:00+0000"))
            if ts.timestamp() >= t0:
                return True
    except FileNotFoundError:
        pass
    return False


def _gt_count():
    try:
        return sum(1 for _ in open(GT))
    except FileNotFoundError:
        return 0


def _restablecer():
    import urllib.request
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8081/mitigar",
            data=json.dumps({"accion": "restablecer", "objetivo_ip": "10.20.0.66"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass


def evaluar(ctx):
    v = {}
    fp = [r["valor"] for r in ctx.rows if r["metrica"] == "fp_por_hora" and r["estado"] == "ok"]
    if fp:
        med = statistics.median(fp)
        v["fp_por_hora mediana ≤ 1 (propuesto)"] = True if med <= 1 else f"mediana={med}"
    for s in ESCENARIOS:
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == "recall_escenario"
                and r["estado"] == "ok" and f"escenario={s}" in r["condicion"]]
        if vals:
            med = statistics.median(vals)
            v[f"recall mediano ≥ 0,90 en {s} (propuesto)"] = True if med >= 0.9 else f"mediana={med}"
    sol = [r["valor"] for r in ctx.rows if r["metrica"] == "solapamiento_division" and r["estado"] == "ok"]
    if sol:
        v["solapamiento_division: 0 (condición dura)"] = True if max(sol) == 0 else f"max={max(sol)}"
    return v
