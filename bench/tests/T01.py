"""T01: ciclo lab-up / lab-down — tiempos de arranque y limpieza (fases granulares)."""
import json
import subprocess
import time

USA_LABORATORIO = False  # la prueba es el propio ciclo del laboratorio


def _lab(ctx, sub, timeout=240):
    return ctx.sh(["sudo", "-E", "infra/lab.sh", sub], timeout=timeout)


def run(ctx):
    ctx.condicion_actual = "ciclo_completo"
    ctx.medir()
    # estado inicial: sin restos del ciclo anterior
    _lab(ctx, "down", timeout=180)
    t0 = time.monotonic()
    _lab(ctx, "compose-up")
    _lab(ctx, "bridge-up")
    _lab(ctx, "devices-up")
    _lab(ctx, "wait-ctl", timeout=120)
    t_ctl = round(time.monotonic() - t0, 3)
    ctx.metrica("t_controlador_conectado", t_ctl, "s")
    t1 = time.monotonic()
    _lab(ctx, "wait-ping", timeout=240)
    t_ping = round(time.monotonic() - t1, 3)
    ctx.metrica("t_ping_matriz", t_ping, "s")
    ctx.raw("arranque", [{"t_ctl_s": t_ctl, "t_ping_s": t_ping}])

    _lab(ctx, "down")
    restos = _restos(ctx)
    ctx.metrica("restos", restos, "conteo")


def _restos(ctx):
    """Contadores de restos tras lab-down: namespaces, veths, puentes, flujos."""
    n = 0
    n += _cuenta(ctx, ["sudo", "ip", "netns", "list"], "lab-")
    for f in ("srvhost", "atk", "mirhost"):
        n += _cuenta_iface(ctx, f)
    try:
        puentes = ctx.sh(["sudo", "ovs-vsctl", "list-br"], check=False)
        if puentes and puentes.strip():
            n += len(puentes.split())
    except Exception:
        pass
    try:
        r = ctx.sh(["docker", "ps", "--format", "{{.Names}}"], check=False)
        n += len([x for x in (r or "").split() if x.startswith("sdn-")])
    except Exception:
        pass
    return n


def _cuenta(ctx, cmd, prefijo):
    try:
        out = ctx.sh(cmd, check=False)
        return len([l for l in out.splitlines() if l.strip().startswith(prefijo)])
    except Exception:
        return 0


def _cuenta_iface(ctx, nombre):
    try:
        out = ctx.sh(["ip", "link", "show", nombre], check=False)
        return 1 if "does not exist" not in out else 0
    except Exception:
        return 0


def evaluar(ctx):
    v = {}
    for metrica, umbral in (("t_controlador_conectado", 60), ("t_ping_matriz", 180)):
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == metrica and r["estado"] == "ok"]
        if vals:
            import statistics
            med = statistics.median(vals)
            v[f"{metrica}: mediana ≤ {umbral} s (propuesto)"] = True if med <= umbral else f"mediana={med}"
    restos = [r["valor"] for r in ctx.rows if r["metrica"] == "restos" and r["estado"] == "ok"]
    v["restos: 0 en 10/10 (condición dura)"] = True if restos and max(restos) == 0 else \
        f"max restos={max(restos) if restos else '?'}"
    return v
