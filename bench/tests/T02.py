"""T02: latencia packet-in→flow-mod y tasa de errores a 10/100/500 packet-in/s,
más descarte de ARP suplantado. La marca temporal t_envío sale del pacer (scapy,
mismo reloj monotónico del kernel que el registro del controlador)."""
import json
import os
import statistics

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SENDTOOLS = os.path.join(ROOT, "bench/tests/sendtools.py")
EVENTOS = os.path.join(ROOT, "runs/lab/controller/events.jsonl")


def run(ctx):
    ventana = ctx.perfil("ventana_s", 10)
    warmup_s = ctx.perfil("warmup_s", 2)
    tasas = ctx.condiciones([10, 100, 500])

    for tasa in tasas:
        cond = f"tasa={tasa}"
        ctx.condicion_actual = cond
        # calentamiento (marcado warmup=1)
        ctx.warmup()
        _pacer(ctx, tasa, warmup_s, cond, solo_raw=True)
        _borrar_flujos_fwd(ctx)  # sin esto, los flujos del warmup absorben la ventana
        # ventana medida
        ctx.medir()
        _pacer(ctx, tasa, ventana, cond)

    # ARP suplantado
    ctx.condicion_actual = "arp_spoof"
    ctx.medir()
    antes = _eventos_arp(ctx)
    ctx.netns_exec("atk", ["python3", SENDTOOLS, "arp-spoof",
                           "--iface", "atkh", "--spa", "10.20.0.50",
                           "--smac", "02:00:00:00:00:77", "--tpa", "10.20.0.200"])
    import time
    deadline = time.monotonic() + 5
    descartado = 0
    while time.monotonic() < deadline and descartado == 0:
        despues = _eventos_arp(ctx)
        if len(despues) > len(antes):
            descartado = 1
            break
        time.sleep(0.2)
    ctx.metrica("arp_suplantado_descartado", descartado, "bool")


def _borrar_flujos_fwd(ctx):
    ctx.sh(["sudo", "ovs-ofctl", "-O", "OpenFlow13", "del-flows", "br0",
            "cookie=0x100/-1"], timeout=30, check=False)


def _pacer(ctx, tasa, ventana_s, cond, solo_raw=False):
    out = ctx.netns_exec("atk", ["python3", SENDTOOLS, "pacer",
                                 "--iface", "atkh",
                                 "--src-ip", "10.20.0.66", "--src-mac", "02:00:00:00:00:42",
                                 "--dst-ip", "10.20.0.200", "--dst-mac", "02:00:00:00:00:c8",
                                 "--tasa", str(tasa), "--ventana", str(ventana_s)],
                         timeout=int(ventana_s + 30), check=False)
    envios = []
    for linea in (out or "").splitlines():
        try:
            envios.append(json.loads(linea))
        except Exception:
            continue
    envios = [e for e in envios if "tp_dst" in e]
    if not envios:
        raise RuntimeError("pacer sin envíos")
    t_ini, t_fin = envios[0]["ts_mono"], envios[-1]["ts_mono"] + 2

    # latencias medidas por el propio controlador (packet_in → flow_mod interno)
    fwd = _fwd_events(ctx, t_ini, t_fin)
    latencias = [f["lat_ms"] for f in fwd]
    errores = max(0, len(envios) - len(fwd))
    ctx.raw("latencias", [{"lat_ms": l} for l in latencias])
    ctx.raw("envios", [{"n": len(envios), "fwd": len(fwd)}])
    if solo_raw:
        return
    n = len(envios)
    ctx.metrica("latencia_p50", round(statistics.median(latencias), 3) if latencias else -1, "ms")
    ctx.metrica("latencia_p95", round(_p95(latencias), 3) if latencias else -1, "ms")
    ctx.metrica("latencia_p99", round(_p99(latencias), 3) if latencias else -1, "ms")
    ctx.metrica("tasa_errores", round(errores / n * 100, 3), "%")


def _fwd_events(ctx, t0, t1):
    try:
        with open(EVENTOS) as f:
            eventos = [json.loads(l) for l in f if l.strip()]
    except FileNotFoundError:
        return []
    return [e for e in eventos if e["tipo"] == "fwd" and t0 - 1 <= e["ts_mono"] <= t1]


def _eventos_arp(ctx):
    try:
        with open(EVENTOS) as f:
            return [json.loads(l) for l in f if '"arp_spoof"' in l]
    except FileNotFoundError:
        return []


def _p95(vals):
    s = sorted(vals)
    return s[min(len(s) - 1, int(len(s) * 0.95))]


def _p99(vals):
    s = sorted(vals)
    return s[min(len(s) - 1, int(len(s) * 0.99))]


def evaluar(ctx):
    v = {}
    for cond in {r["condicion"] for r in ctx.rows if r["metrica"] == "latencia_p95"}:
        vals = [r["valor"] for r in ctx.rows
                if r["metrica"] == "latencia_p95" and r["condicion"] == cond
                and r["estado"] == "ok" and r["warmup"] == 0]
        if vals:
            import statistics
            med = statistics.median(vals)
            v[f"latencia_p95 mediana ≤ 50 ms en {cond} (propuesto)"] = \
                True if med <= 50 else f"mediana={med} ms"
    errores = [r["valor"] for r in ctx.rows if r["metrica"] == "tasa_errores" and r["estado"] == "ok"]
    v["tasa_errores: 0 en todas las repeticiones"] = True if errores and max(errores) == 0 else \
        f"max={max(errores) if errores else '?'} %"
    arps = [r["valor"] for r in ctx.rows if r["metrica"] == "arp_suplantado_descartado"]
    v["arp_suplantado_descartado: 10/10"] = True if arps and min(arps) == 1 else \
        f"{sum(arps)}/{len(arps)}" if arps else "sin datos"
    return v
