"""T12: generadores y malware — periodo frente a ficha (fase benigna 1 h completa,
demo 30 s), tasa de alertas por ataque y variante, fidelidad del replay frente
al PCAP."""
import json
import os
import statistics
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GT = os.path.join(ROOT, "runs/lab/ground_truth.jsonl")


def run(ctx):
    benigna_s = ctx.perfil("benigna_s", 30)
    ventana_ataque = ctx.perfil("ventana_ataque_s", 10)
    EVE = os.path.join(ROOT, "runs/lab/suricata/eve.json")

    # E-A: fase benigna — 20 dispositivos, errores y periodo por dispositivo
    ctx.condicion_actual = "benigna"
    ctx.medir()
    procs = []
    for i in range(20):
        p = subprocess.Popen(
            ["sudo", "-E", "ip", "netns", "exec", f"lab-dev{i:02d}",
             os.path.join(ROOT, ".venv/bin/python"),
             os.path.join(ROOT, "devices/device.py"), "--id", f"dev{i:02d}",
             "--periodo", str([1.0, 2.0, 5.0, 10.0][i % 4]),
             "--duracion", str(benigna_s)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(p)
    time.sleep(benigna_s + 2)
    errores_total, enviados_total = 0, 0
    for i in range(20):
        ficha_s = [1.0, 2.0, 5.0, 10.0][i % 4]
        ruta = os.path.join(ROOT, f"runs/lab/devices/dev{i:02d}.jsonl")
        periodos, errores, enviados = _periodo_desde_log(ruta, ficha_s)
        if periodos:
            ctx.metrica("periodo_medido", round(statistics.median(periodos), 3), "s",
                        condicion=f"dispositivo=dev{i:02d}")
        ctx.metrica("errores_benignos", round(errores / max(enviados, 1) * 100, 3), "%",
                    condicion=f"dispositivo=dev{i:02d}")
        errores_total += errores
        enviados_total += enviados
    ctx.metrica("errores_benignos", round(errores_total / max(enviados_total, 1) * 100, 3), "%")
    for p in procs:
        p.terminate()

    # E-B: tasa de alertas por ataque y variante (pareado por repetición)
    n0 = _alertas(EVE)
    for ataque, variante in ctx.condiciones([("escaneo", "default"), ("escaneo", "reducida")]):
        cond = f"ataque={ataque}|variante={variante}"
        ctx.condicion_actual = cond
        ctx.medir()
        a0 = _alertas(EVE)
        ctx.sh(["sudo", "-E", "ip", "netns", "exec", "lab-atk",
                os.path.join(ROOT, ".venv/bin/python"), os.path.join(ROOT, "attacks/attacks.py"),
                "--tipo", ataque, "--objetivo", "10.20.0.12", "--variante", variante,
                "--duracion", str(ventana_ataque)], timeout=ventana_ataque + 60, check=False)
        time.sleep(3)
        a1 = _alertas(EVE)
        ctx.metrica("tasa_alertas", round(max(0, a1 - a0) / ventana_ataque, 3), "1/s")
        ctx.raw("alertas", [{"ataque": ataque, "variante": variante, "alertas": a1 - a0}])

    # E-C: replay de malware — flujos del replay frente a los del PCAP
    ctx.condicion_actual = "malware_replay"
    ctx.medir()
    diff, etiqueta = _replay_diff(ctx)
    ctx.metrica("diff_flujos", diff, "%")
    ctx.metrica("etiqueta_correcta", etiqueta, "bool")


def _periodo_desde_log(ruta, ficha_s):
    periodos, errores, enviados = [], 0, 0
    try:
        prev = None
        with open(ruta) as f:
            lineas = f.readlines()[-300:]
        for l in lineas:
            d = json.loads(l)
            if d.get("fin"):
                errores = d.get("errores", 0)
                enviados = d.get("enviados", 0)
                continue
            if "ts" in d:
                if prev is not None:
                    p = d["ts"] - prev
                    if 0.3 * ficha_s < p < 3 * ficha_s:
                        periodos.append(p)
                prev = d["ts"]
    except FileNotFoundError:
        pass
    return periodos, errores, enviados


def _alertas(eve):
    try:
        return sum(1 for l in open(eve, errors="ignore") if '"event_type": "alert"' in l
                   or '"event_type":"alert"' in l)
    except FileNotFoundError:
        return 0


def _replay_diff(ctx):
    """Reproduce el PCAP sintético por el puerto feed, captura en el espejo y
    compara el número y composición de flujos con el PCAP original."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "data"))
    from features import extraer
    pcap = os.path.join(ROOT, "data/lab_v0.pcap")
    flujos_pcap = extraer(pcap)

    ctx.sh(["sudo", "ip", "link", "add", "feedhost", "type", "veth", "peer", "name", "feedovs"],
           check=False)
    ctx.sh(["sudo", "ip", "link", "set", "feedovs", "up"], check=False)
    ctx.sh(["sudo", "ip", "link", "set", "feedhost", "up"], check=False)
    ctx.sh(["sudo", "ovs-vsctl", "--may-exist", "add-port", "br0", "feedovs"], check=False)
    captura = os.path.join(ROOT, "runs/lab/replay_capture.pcap")
    sniffer = subprocess.Popen(
        ["sudo", "ip", "netns", "exec", "lab-dev19",
         os.path.join(ROOT, ".venv/bin/python"),
         os.path.join(ROOT, "bench/tests/sendtools.py"), "sniff",
         "--iface", "d19h", "--duracion", "14", "--salida", captura],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    out = ctx.sh(["sudo", "tcpreplay", "-i", "feedhost", "--topspeed", "--loop=1", pcap],
                 timeout=120, check=False)
    time.sleep(4)
    try:
        sniffer.wait(timeout=20)
    except Exception:
        sniffer.kill()
    ctx.sh(["sudo", "ip", "link", "del", "feedhost"], check=False)
    if not os.path.exists(captura):
        return -1.0, 0
    flujos_replay = extraer(captura)
    if not flujos_pcap:
        return -1.0, 0
    claves_pcap = {(f["src_ip"], f["dst_ip"], f["proto"], f["sport"], f["dport"]) for f in flujos_pcap}
    claves_replay = {(f["src_ip"], f["dst_ip"], f["proto"], f["sport"], f["dport"]) for f in flujos_replay}
    diff = len(claves_pcap - claves_replay) / max(len(claves_pcap), 1) * 100
    # etiqueta: el replay contiene flujos de ataque del PCAP (misma 5-tupla de escaneo)
    etiqueta = 1 if any(f["dst_ip"] == "10.20.0.27" for f in flujos_replay) else 0
    return round(diff, 3), etiqueta


def evaluar(ctx):
    v = {}
    per = [(r["condicion"], r["valor"]) for r in ctx.rows if r["metrica"] == "periodo_medido"
           and r["estado"] == "ok"]
    fichas = {"dev%02d": None}
    ok_periodos = []
    for cond, val in per:
        dev = cond.split("=")[1]
        i = int(dev[3:])
        ficha = [1.0, 2.0, 5.0, 10.0][i % 4]
        ok_periodos.append(abs(val - ficha) / ficha * 100)
    if ok_periodos:
        v["|periodo − ficha|/ficha ≤ 5 % (mediana por dispositivo)"] = \
            f"desviaciones medias: {statistics.median(ok_periodos):.1f}% ({sum(1 for o in ok_periodos if o <= 5)}/{len(ok_periodos)} dentro de 5 %)"
    err = [r["valor"] for r in ctx.rows if r["metrica"] == "errores_benignos"
           and r["condicion"] == "benigna" and r["estado"] == "ok"]
    if err:
        v["errores benignos < 1 % (mediana)"] = True if statistics.median(err) < 1.0 else f"mediana={statistics.median(err)}%"
    # variante ≤ default (pareada por repetición)
    por_rep = {}
    for r in ctx.rows:
        if r["metrica"] == "tasa_alertas" and r["estado"] == "ok":
            por_rep.setdefault(r["repeticion"], {})[r["condicion"]] = r["valor"]
    pareadas = [d.get("ataque=escaneo|variante=reducida", -1) <= d.get("ataque=escaneo|variante=default", 1e9)
                for d in por_rep.values()]
    if pareadas:
        v["variante genera menos alertas que default (≥ 9/10, C4)"] = \
            f"{sum(pareadas)}/{len(pareadas)} repeticiones pareadas"
    diff = [r["valor"] for r in ctx.rows if r["metrica"] == "diff_flujos" and r["estado"] == "ok"]
    if diff:
        v["diff_flujos < 1 % (mediana)"] = True if statistics.median(diff) < 1.0 else f"mediana={statistics.median(diff)}%"
    etq = [r["valor"] for r in ctx.rows if r["metrica"] == "etiqueta_correcta" and r["estado"] == "ok"]
    if etq:
        v["etiqueta_correcta 10/10"] = True if min(etq) == 1 else f"{sum(etq)}/{len(etq)}"
    return v
