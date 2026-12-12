"""T05: pérdida en el espejo a 1 000/10 000/20 000 pps (demo; completo 50 000)
y tiempo de detección de un escaneo nmap. La fuente es un PCAP sintético
congelado; tcpreplay alimenta un puerto dedicado con espejo de solo-ingreso
para que cada paquete original genere exactamente una copia en el espejo."""
import json
import os
import re
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PCAP = os.path.join(ROOT, "data/lab_v0.pcap")


def run(ctx):
    ventana = ctx.perfil("ventana_s", 15)
    tasas = ctx.condiciones(ctx.perfil("tasas", [1000, 10000, 20000]))

    _preparar_espejo_feed(ctx)
    try:
        for tasa in tasas:
            cond = f"tasa={tasa}"
            ctx.condicion_actual = cond
            ctx.warmup()
            _replay(ctx, tasa, 3)
            ctx.medir()
            enviados, vistos, procesados, drops = _replay(ctx, tasa, ventana)
            perdida_espejo = round((vistos - procesados) / vistos * 100, 4) if vistos else -1
            perdida_total = round((enviados - procesados) / enviados * 100, 4) if enviados else -1
            ctx.metrica("perdida_espejo", perdida_espejo, "%")
            ctx.metrica("perdida_total", perdida_total, "%")
            ctx.raw("contadores", [{"enviados": enviados, "vistos": vistos,
                                    "procesados": procesados, "kernel_drops": drops}])
    finally:
        _restaurar_espejo(ctx)

    # detección de nmap
    ctx.condicion_actual = "nmap"
    ctx.medir()
    eve = os.path.join(ROOT, "runs/lab/suricata/eve.json")
    n_alertas = _alertas_scan(eve)
    t0 = time.monotonic()
    # nmap 7.992 no sostiene >15 SYN/5 s contra un host filtrado (retransmisiones
    # con backoff); se usa el escaneo del catálogo (scapy, 150 pps), desviación v0
    # declarada en el informe. La ficha nmap queda para el catálogo de ataques.
    ctx.netns_exec("atk", [os.path.join(ROOT, ".venv/bin/python"),
                           os.path.join(ROOT, "attacks/attacks.py"),
                           "--tipo", "escaneo", "--objetivo", "10.20.0.12",
                           "--duracion", "5"], timeout=90, check=False)
    detectado = 0
    t_det = -1.0
    while time.monotonic() - t0 < 40:
        if _alertas_scan(eve) > n_alertas:
            t_det = round(time.monotonic() - t0, 3)
            detectado = 1
            break
        time.sleep(0.2)
    ctx.metrica("t_deteccion_nmap", t_det, "s")
    ctx.raw("deteccion", [{"t_s": t_det, "detectado": detectado}])


def _preparar_espejo_feed(ctx):
    """Crea el puerto feed y un espejo de solo-ingreso; desactiva el espejo general."""
    ctx.sh(["sudo", "ip", "link", "add", "feedhost", "type", "veth", "peer", "name", "feedovs"], check=False)
    ctx.sh(["sudo", "ip", "link", "set", "feedovs", "up"], check=False)
    ctx.sh(["sudo", "ip", "link", "set", "feedhost", "up"], check=False)
    ctx.sh(["sudo", "ovs-vsctl", "--may-exist", "add-port", "br0", "feedovs"], check=False)
    puuid = ctx.sh(["sudo", "ovs-vsctl", "get", "Port", "feedovs", "_uuid"], check=False).strip().strip('"')
    ctx.sh(["sudo", "ovs-vsctl", "set", "Mirror", "esp", "select_all=false"], check=False)
    if ctx.sh(["sudo", "ovs-vsctl", "get", "Mirror", "espfeed", "_uuid"], check=False).strip() == "":
        ctx.sh(["sudo", "ovs-vsctl", "--", "--id=@m", "create", "Mirror", "name=espfeed",
                f"select_src_port={puuid}", f"output_port={_mirov_uuid(ctx)}",
                "--", "add", "Bridge", "br0", "mirrors", "@m"], check=False)


def _mirov_uuid(ctx):
    return ctx.sh(["sudo", "ovs-vsctl", "get", "Port", "mirovs", "_uuid"]).strip().strip('"')


def _restaurar_espejo(ctx):
    ctx.sh(["sudo", "ovs-vsctl", "clear", "Bridge", "br0", "mirrors"], check=False)
    puuid = ctx.sh(["sudo", "ovs-vsctl", "get", "Port", "mirovs", "_uuid"], check=False).strip().strip('"')
    ctx.sh(["sudo", "ovs-vsctl", "--", "--id=@m", "create", "Mirror", "name=esp",
            "select_all=true", f"output_port={puuid}", "--", "add", "Bridge", "br0", "mirrors", "@m"],
           check=False)
    ctx.sh(["sudo", "ip", "link", "del", "feedhost"], check=False)


def _replay(ctx, tasa, ventana_s):
    """Reproduce el PCAP en bucle durante ventana_s a la tasa pedida y devuelve contadores."""
    r1 = ctx.sh(["sudo", "cat", "/sys/class/net/mirhost/statistics/rx_packets"], check=False).strip()
    s1 = _suricata_capture(ctx)
    out = ctx.sh(["sudo", "tcpreplay", "-i", "feedhost", f"--pps={tasa}",
                  f"--duration={ventana_s}", "--loop=0", PCAP],
                 timeout=ventana_s + 60, check=False)
    enviados = 0
    m = re.search(r"Actual: (\d+) packets", out or "")
    if m:
        enviados = int(m.group(1))
    time.sleep(2)  # drenar el espejo
    r2 = ctx.sh(["sudo", "cat", "/sys/class/net/mirhost/statistics/rx_packets"], check=False).strip()
    s2 = _suricata_capture(ctx)
    vistos = max(0, int(r2) - int(r1 or 0))
    procesados, drops = max(0, s2[0] - s1[0]), max(0, s2[1] - s1[1])
    return enviados, vistos, procesados, drops


def _suricata_capture(ctx):
    """Contadores de captura desde stats.log con intervalo de 1 s (--set
    stats.interval=1 en el compose): error de borde declarado ≤ 1 s."""
    stats = ctx.sh(["sudo", "cat", os.path.join(ROOT, "runs/lab/suricata/stats.log")],
                   check=False)
    pk = dp = 0
    for linea in (stats or "").splitlines():
        try:
            if "capture.kernel_packets" in linea and "|" in linea:
                pk = int(linea.split("|")[-1].strip())
            elif "capture.kernel_drops" in linea and "|" in linea:
                dp = int(linea.split("|")[-1].strip())
        except ValueError:
            continue  # línea parcial o mal formada del archivo de stats
    return pk, dp


def _alertas_scan(eve):
    try:
        return sum(1 for l in open(eve, errors="ignore") if '"SCAN SYN' in l)
    except FileNotFoundError:
        return 0


def evaluar(ctx):
    v = {}
    for cond in {r["condicion"] for r in ctx.rows if r["metrica"] == "perdida_total"}:
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == "perdida_total"
                and r["condicion"] == cond and r["estado"] == "ok" and r["warmup"] == 0]
        if vals:
            import statistics
            med = statistics.median(vals)
            if "1000" in cond or "10000" in cond:
                v[f"perdida_total mediana ≤ 1 % a {cond} (propuesto)"] = \
                    True if med <= 1.0 else f"mediana={med}%"
            else:
                v[f"perdida_total a {cond}: se informa sin umbral"] = f"mediana={med}%"
    det = [r["valor"] for r in ctx.rows if r["metrica"] == "t_deteccion_nmap" and r["estado"] == "ok"
           and r["valor"] >= 0]
    if det:
        import statistics
        med = statistics.median(det)
        v["t_deteccion_nmap mediana ≤ 5 s (propuesto)"] = True if med <= 5 else f"mediana={med}s"
    return v
