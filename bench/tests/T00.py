"""T00: estabilidad y duración de make verify por tarea (10 ejecuciones por WP)."""
import subprocess
import time

USA_LABORATORIO = False
WPS = ["X1", "X2"]


def run(ctx):
    for wp in ctx.condiciones(WPS):
        ctx.condicion_actual = wp
        ctx.medir()
        t0 = time.monotonic()
        out = ctx.sh(["bash", f"verify/{wp}.sh"], timeout=120)
        dur = round(time.monotonic() - t0, 3)
        ctx.metrica("duracion", dur, "s", wp)
        ctx.metrica("resultado", 1 if out is not None else 0, "bool", wp)
        ctx.raw("ejecuciones", [{"duracion_s": dur, "wp": wp}])


def evaluar(ctx):
    # H1: 10/10 con código 0 (toda rep es válida, no hubo fallos); H2: CV < 10 %
    verdicts = {}
    vals = [r["valor"] for r in ctx.rows
            if r["metrica"] == "duracion" and r["estado"] == "ok" and r["warmup"] == 0]
    import statistics
    if len(vals) >= 4:
        cv = statistics.stdev(vals) / statistics.fmean(vals) * 100
        verdicts["CV de duración < 10 %; si no, VER documenta la fuente de variación en report.md"] = \
            True if cv < 10 else f"CV={cv:.1f}%"
    verdicts["10/10 con código 0; un solo fallo marca el verify como inestable"] = \
        True if not ctx.errores else f"{len(ctx.errores)} fallos conservados"
    return verdicts
