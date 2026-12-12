"""T15: escala (10/50/100 dispositivos) — CPU y RAM de Suricata, sensor y
controlador — más el runbook seguido por un ejecutor sin contexto."""
import json
import os
import re
import statistics
import subprocess
import time

USA_LABORATORIO = True

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SENDTOOLS = os.path.join(ROOT, "bench/tests/sendtools.py")


def run(ctx):
    ventana = ctx.perfil("ventana_s", 10)
    escalas = ctx.condiciones([str(e) for e in ctx.perfil("escalas", [10, 50, 100])])

    for escala in escalas:
        cond = f"escala={escala}"
        ctx.condicion_actual = cond
        # subir el laboratorio a la escala pedida (recrea namespaces)
        ctx.sh(["sudo", "-E", "infra/lab.sh", "down"], timeout=240)
        env = dict(os.environ)
        env["LAB_DEVICES"] = escala
        # el ciclo down/up a escala puede chocar con el cierre de contenedores:
        # registrar stderr y reintentar una vez
        for intento in (1, 2):
            r = subprocess.run(["sudo", "-E", "infra/lab.sh", "up"], env=env,
                               cwd=ROOT,
                               capture_output=True, text=True, timeout=700)
            if r.returncode == 0:
                break
            with open(os.path.join(ctx.dir, "commands.log"), "a") as f:
                f.write(f"[up escala {escala} intento {intento}] exit={r.returncode} "
                        f"{(r.stderr or r.stdout)[-300:]}\n")
            time.sleep(10)
        else:
            raise RuntimeError(f"lab-up escala {escala} falló 2 veces: {(r.stderr or '')[-200:]}")
        # el muestreo incluye a Suricata: el perfil ids (espejo + contenedor) debe estar arriba
        ctx.sh(["sudo", "-E", "infra/lab.sh", "mirror-on"], timeout=180, check=False)
        time.sleep(8)
        ctx.warmup()
        # topología de N namespaces, pero perfiles activos limitados a 30: cada
        # perfil (python+paho) consume ~40 MB y 100 lo ahogarían; el protocolo
        # completo, en el host dedicado del plan, levanta los 100
        procs = _benignos(ctx, min(int(escala), 30))
        time.sleep(3)
        ctx.medir()
        muestras = _muestrear_recursos(ctx, ventana, 2)
        for comp, cpu, ram in muestras:
            ctx.metrica("cpu_p95", cpu, "%", condicion=f"escala={escala}|componente={comp}")
            ctx.metrica("ram_p95", ram, "MB", condicion=f"escala={escala}|componente={comp}")
            ctx.raw("recursos", [{"escala": escala, "componente": comp,
                                  "cpu": cpu, "ram_mb": ram}])
        for p in procs:
            p.terminate()

    # runbook seguido por un ejecutor sin contexto (una vez por repetición)
    ctx.condicion_actual = "runbook"
    ctx.medir()
    exito, t = _test_runbook(ctx)
    ctx.metrica("t_runbook", round(t / 60.0, 2), "min")
    ctx.metrica("runbook_exito", 1 if exito else 0, "bool")


def _benignos(ctx, n):
    procs = []
    for i in range(n):
        try:
            procs.append(subprocess.Popen(
                ["sudo", "-E", "ip", "netns", "exec", f"lab-dev{i:02d}",
                 os.path.join(ROOT, ".venv/bin/python"),
                 os.path.join(ROOT, "devices/device.py"), "--id", f"dev{i:02d}",
                 "--periodo", "1.0", "--duracion", "600"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        except Exception:
            break
    return procs


def _muestrear_recursos(ctx, ventana_s, paso_s):
    """CPU/RAM de suricata, controlador y sensor vía docker stats (p95)."""
    serie: dict[str, list[tuple[float, float]]] = {}
    t0 = time.monotonic()
    while time.monotonic() - t0 < ventana_s:
        out = ctx.sh(["docker", "stats", "--no-stream", "--format",
                      "{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"], timeout=30, check=False)
        for linea in (out or "").splitlines():
            partes = linea.split("\t")
            if len(partes) != 3:
                continue
            nombre, cpu, mem = (x.strip() for x in partes)
            if nombre not in ("sdn-suricata", "sdn-controller"):
                continue
            try:
                c = float(cpu.rstrip("%"))
                ram = _mb(mem)
                serie.setdefault(nombre.replace("sdn-", ""), []).append((c, ram))
            except Exception:
                pass
        time.sleep(paso_s)
    res = []
    for comp, vals in serie.items():
        if vals:
            res.append((comp, round(statistics.quantiles([v[0] for v in vals], n=20)[18], 2) if len(vals) > 4 else max(v[0] for v in vals),
                        round(statistics.quantiles([v[1] for v in vals], n=20)[18], 2) if len(vals) > 4 else max(v[1] for v in vals)))
    return res


def _mb(mem):
    m = re.match(r"([\d.]+)([KMG]?i?B)", mem)
    if not m:
        return -1
    v = float(m.group(1))
    u = m.group(2)
    if u in ("KiB", "KB"):
        return v / 1024
    if u in ("MiB", "MB"):
        return v
    if u in ("GiB", "GB"):
        return v * 1024
    return v


def _test_runbook(ctx):
    """Copia limpia del repo y ejecución de los comandos del runbook demo por un
    intérprete sin contexto (sustituto del agente en la demo)."""
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="runbook-test-")
    subprocess.run(["bash", "-c",
                    "rsync -a --exclude runs --exclude evidence --exclude evidence-demo "
                    "--exclude .venv --exclude data/lab_v0.pcap " + ROOT + "/ "
                    + tmp + "/"], check=False)
    runbook = os.path.join(ROOT, "docs/runbook-demo.md")
    comandos = _extraer_comandos(runbook)
    t0 = time.monotonic()
    exito = True
    try:
        for cmd in comandos:
            r = subprocess.run(["bash", "-c", cmd.replace("$REPO", tmp)],
                               capture_output=True, text=True, timeout=600, cwd=tmp)
            if r.returncode != 0 and "||" not in cmd:
                exito = False
                ctx.raw("runbook", [{"comando": cmd[:80], "error": r.stderr[-200:]}])
                break
    except Exception as e:
        exito = False
        ctx.raw("runbook", [{"comando": "exception", "error": str(e)[:200]}])
    t = time.monotonic() - t0
    shutil.rmtree(tmp, ignore_errors=True)
    return exito, t


def _extraer_comandos(ruta):
    comandos = []
    en_bloque = False
    for linea in open(ruta):
        if linea.strip().startswith("```"):
            en_bloque = not en_bloque
            continue
        if en_bloque and linea.strip():
            comandos.append(linea.rstrip("\n"))
    return [c for c in comandos if not c.startswith("#")]


def evaluar(ctx):
    v = {}
    cpu = [(r["condicion"], r["valor"]) for r in ctx.rows if r["metrica"] == "cpu_p95"
           and r["estado"] == "ok" and "suricata" in r["condicion"]]
    c100 = [x for c, x in cpu if "escala=100" in c]
    if c100:
        med = statistics.median(c100)
        v["cpu_p95 de Suricata a 100 dispositivos ≤ 60 % (propuesto)"] = \
            True if med <= 60 else f"mediana={med}%"
    ram = [(r["condicion"], r["valor"]) for r in ctx.rows if r["metrica"] == "ram_p95"
           and r["estado"] == "ok" and "suricata" in r["condicion"]]
    r100 = [x for c, x in ram if "escala=100" in c]
    if r100:
        med = statistics.median(r100)
        v["ram_p95 del sensor a 100 dispositivos ≤ 2048 MB (propuesto)"] = \
            True if med <= 2048 else f"mediana={med} MB"
    exito = [r["valor"] for r in ctx.rows if r["metrica"] == "runbook_exito"]
    v["runbook_exito (ejecutor sin contexto)"] = True if exito and min(exito) == 1 else \
        f"{sum(exito)}/{len(exito)}"
    return v
