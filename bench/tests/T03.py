"""T03: caudal y latencia del datapath — reglas instaladas (controlador activo)
frente a línea base (controlador detenido + reglas estáticas idénticas)."""
import json
import os
import statistics
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run(ctx):
    # servidor iperf3 limpio por repetición (sesiones abortadas lo bloquean):
    # contenedor recién creado (no restart) y sonda de disponibilidad
    ctx.sh(["docker", "rm", "-sf", "sdn-iperf3"], timeout=60, check=False)
    _esperar_iperf3(ctx)
    tcp_s = ctx.perfil("tcp_s", 10)
    udp_s = ctx.perfil("udp_s", 15)
    pings_n = ctx.perfil("pings", 50)
    udp_mbps = ctx.perfil("udp_mbps", 100)
    condiciones = ctx.condiciones([(r, p) for r in ("con_controlador", "sin_controlador")
                                   for p in ("tcp", "udp")])

    for ruta, proto in condiciones:
        cond = f"{ruta}|{proto}"
        ctx.condicion_actual = cond
        ctx.medir()
        _activar(ctx, ruta)
        if proto == "tcp":
            out = ctx.netns_exec("dev01", ["iperf3", "-c", "10.20.0.200", "-t", str(tcp_s), "-J"],
                                 timeout=tcp_s + 30)
            res = json.loads(out)
            ctx.metrica("caudal", round(res["end"]["sum_received"]["bits_per_second"] / 1e6, 2), "Mbit/s")
        else:
            out = ctx.netns_exec("dev01", ["iperf3", "-c", "10.20.0.200", "-u", "-b", f"{udp_mbps}M",
                                           "-t", str(udp_s), "-J"], timeout=udp_s + 60, check=False)
            res = json.loads(out)
            if res.get("error"):
                raise RuntimeError(f"iperf3 UDP: {res['error'][:200]}")
            suma = res["end"]["sum"]
            ctx.metrica("perdida_udp", round(suma["lost_percent"], 3), "%")
            ctx.metrica("jitter_udp", round(suma["jitter_ms"], 3), "ms")
            ctx.raw("udp", [{"perdida": suma["lost_percent"], "jitter_ms": suma["jitter_ms"]}])
        # RTT en ambas rutas
        out = ctx.netns_exec("dev02", ["python3", os.path.join(ROOT, "bench/tests/sendtools.py"),
                                       "pings", "--dst", "10.20.0.200", "--n", str(pings_n)],
                             timeout=pings_n // 10 + 30)
        rtt = [json.loads(l)["lat_ms"] for l in out.splitlines() if '"lat_ms"' in l]
        if rtt:
            ctx.metrica("rtt_p50", round(statistics.median(rtt), 3), "ms")
            ctx.metrica("rtt_p95", round(sorted(rtt)[int(len(rtt) * 0.95)], 3), "ms")
            ctx.raw("rtt", [{"lat_ms": v} for v in rtt])
        _restaurar(ctx, ruta)


def _esperar_iperf3(ctx):
    """Levanta el servidor iperf3 en un contenedor nuevo y comprueba que acepta
    una conexión de prueba (reintenta hasta 5 veces)."""
    ctx.sh(["docker", "compose", "-f", "infra/docker-compose.yml", "up", "-d", "iperf3srv"],
           timeout=60, check=False)
    for i in range(5):
        time.sleep(1)
        out = ctx.netns_exec("dev01", ["iperf3", "-c", "10.20.0.200", "-t", "1", "-J"],
                             timeout=30, check=False)
        try:
            if json.loads(out)["end"]["sum_sent"]["bits_per_second"] > 0:
                return
        except Exception:
            continue
    raise RuntimeError("servidor iperf3 no disponible tras 5 intentos")


def _activar(ctx, ruta):
    if ruta == "sin_controlador":
        ctx.sh(["docker", "stop", "sdn-controller"], timeout=60)
        # mismas reglas que instala el controlador, estáticas
        for cmd in (["sudo", "ovs-ofctl", "-O", "OpenFlow13", "add-flow", "br0",
                     "priority=100,arp,actions=NORMAL"],
                    ["sudo", "ovs-ofctl", "-O", "OpenFlow13", "add-flow", "br0",
                     "priority=100,ip,in_port=24,dl_src=02:00:00:00:00:42,actions=NORMAL"],
                    ["sudo", "ovs-ofctl", "-O", "OpenFlow13", "add-flow", "br0",
                     "priority=100,ip,actions=NORMAL"]):
            ctx.sh(cmd)
    else:
        _restaurar(ctx, "sin_controlador")


def _restaurar(ctx, ruta):
    if ruta == "sin_controlador":
        ctx.sh(["sudo", "ovs-ofctl", "-O", "OpenFlow13", "del-flows", "br0"], timeout=60)
        ctx.sh(["docker", "start", "sdn-controller"], timeout=60)
        time.sleep(3)
        # del-flows borra también la regla table-miss; el controlador ya conectado
        # no la reinstala (solo lo hace en el saludo OF): sin ella, con fail_mode
        # secure, todo paquete se descarta y ARP jamás resuelve
        ctx.sh(["sudo", "ovs-ofctl", "-O", "OpenFlow13", "add-flow", "br0",
                "priority=0,actions=controller(max_len=65509)"], timeout=60)


def evaluar(ctx):
    v = {}
    for proto in ("tcp", "udp"):
        con = [r["valor"] for r in ctx.rows if r["metrica"] == "caudal" and
               r["condicion"] == f"con_controlador|{proto}" and r["estado"] == "ok"]
        sin = [r["valor"] for r in ctx.rows if r["metrica"] == "caudal" and
               r["condicion"] == f"sin_controlador|{proto}" and r["estado"] == "ok"]
    con = [r["valor"] for r in ctx.rows if r["metrica"] == "caudal" and r["estado"] == "ok"
           and "con_controlador" in r["condicion"]]
    sin = [r["valor"] for r in ctx.rows if r["metrica"] == "caudal" and r["estado"] == "ok"
           and "sin_controlador" in r["condicion"]]
    if con and sin:
        ratios = [c / s for c, s in zip(sorted(con), sorted(sin)) if s]
        import statistics
        med = statistics.median(ratios)
        v["ratio caudal con/sin controlador ≥ 0,95 (propuesto)"] = True if med >= 0.95 else f"mediana={med:.3f}"
    p95c = [r["valor"] for r in ctx.rows if r["metrica"] == "rtt_p95" and r["estado"] == "ok"
            and "con_controlador" in r["condicion"]]
    p95s = [r["valor"] for r in ctx.rows if r["metrica"] == "rtt_p95" and r["estado"] == "ok"
            and "sin_controlador" in r["condicion"]]
    if p95c and p95s:
        import statistics
        d = statistics.median(p95c) - statistics.median(p95s)
        v["Δrtt_p95 ≤ 1 ms (propuesto)"] = True if abs(d) <= 1.0 else f"Δ={d:.2f} ms"
    return v
