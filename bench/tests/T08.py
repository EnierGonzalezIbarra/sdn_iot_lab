"""T08: coste del sondeo de estadísticas (CPU del controlador) a 1/5/10 s y
error de los contadores frente a dump-ports con tráfico detenido."""
import json
import os
import re
import statistics
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run(ctx):
    ventana = ctx.perfil("ventana_s", 20)
    intervalos = ctx.condiciones(ctx.perfil("intervalos", [1, 5, 10]))

    for intervalo in intervalos:
        cond = f"intervalo={intervalo}s"
        ctx.condicion_actual = cond
        ctx.warmup()
        # perfil benigno ligero durante la ventana (5 dispositivos)
        procs = [_dispositivo(ctx, i) for i in range(5)]
        time.sleep(3)
        ctx.medir()
        cpu = _cpu_ventana(ctx, ventana, intervalo)
        ctx.metrica("cpu_controlador", cpu, "%")
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait(timeout=10)

        # error de contadores: tráfico pausado, 200 paquetes conocidos, comparación exacta
        ctx.condicion_actual = cond
        _paquete_conocido(ctx, n=200)
        time.sleep(2)
        polled = _stats_ports(ctx, "26")["rx_packets"]
        truth = _dump_ports_rx(ctx)
        if truth and polled >= 0:
            err = abs(polled - truth) / max(truth, 1) * 100
            ctx.metrica("error_contadores", round(err, 4), "%")
            ctx.raw("contadores", [{"polled": polled, "dump_ports": truth}])


def _dispositivo(ctx, i):
    """Arranca un perfil de dispositivo ligero y devuelve el proceso."""
    p = subprocess.Popen(
        ["sudo", "-E", "ip", "netns", "exec", f"lab-dev{i:02d}",
         os.path.join(ROOT, ".venv/bin/python"),
         os.path.join(ROOT, "devices/device.py"), "--id", f"dev{i:02d}",
         "--periodo", "1.0", "--duracion", "600"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ctx.raw("perfil", [{"dev": i, "pid": p.pid}])
    return p


def _cpu_ventana(ctx, ventana_s, intervalo):
    """CPU del contenedor del controlador: docker stats muestreado cada intervalo."""
    muestras = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < ventana_s:
        out = ctx.sh(["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}",
                      "sdn-controller"], timeout=30, check=False)
        try:
            muestras.append(float(out.strip().rstrip("%")))
        except Exception:
            pass
        time.sleep(intervalo)
    return round(statistics.fmean(muestras), 2) if muestras else -1


def _paquete_conocido(ctx, n=200):
    """n pings desde dev01 para generar un número conocido de paquetes."""
    ctx.netns_exec("dev01", ["python3", os.path.join(ROOT, "bench/tests/sendtools.py"),
                             "pings", "--dst", "10.20.0.200", "--n", str(n), "--intervalo", "0.01"],
                   timeout=60, check=False)


def _stats_ports(ctx, puerto):
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:8081/stats/ports", timeout=6) as r:
            d = json.loads(r.read())
        return d.get(puerto, {"rx_packets": -1})
    except Exception:
        return {"rx_packets": -1}


def _dump_ports_rx(ctx):
    out = ctx.sh(["sudo", "ovs-ofctl", "-O", "OpenFlow13", "dump-ports", "br0"],
                 timeout=30, check=False)
    # puerto 26 (d0ovs, primer dispositivo)
    for bloque in (out or "").split("port "):
        if bloque.strip().startswith("26"):
            m = re.search(r"rx pkts=(\d+)", bloque)
            if m:
                return int(m.group(1))
    return None


def evaluar(ctx):
    v = {}
    vals = [r["valor"] for r in ctx.rows if r["metrica"] == "cpu_controlador"
            and r["estado"] == "ok" and "intervalo=1s" in r["condicion"] and r["warmup"] == 0]
    if vals:
        import statistics
        med = statistics.median(vals)
        v["cpu_controlador a 1 s: mediana ≤ 10 % (propuesto)"] = True if med <= 10 else f"mediana={med}%"
    err = [r["valor"] for r in ctx.rows if r["metrica"] == "error_contadores" and r["estado"] == "ok"]
    if err:
        import statistics
        med = statistics.median(err)
        v["error_contadores: mediana ≤ 1 % (propuesto)"] = True if med <= 1.0 else f"mediana={med}%"
    return v
