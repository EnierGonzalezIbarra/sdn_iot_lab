"""Arnés de pruebas v0 (W0.5-lite).

Responsabilidades: lease exclusivo del laboratorio, 10 repeticiones con estado
limpio, orden de condiciones barajado con semilla registrada, warmup marcado,
CSV en formato largo (results.csv), muestras crudas (raw/), summary.csv solo por
script, env.json, commands.log, report.md y manifest.sha256.

Modo demo: `--demo` reescala las ventanas según bench/demo_profile.json, escribe
en evidence-demo/ (nunca en evidence/) y anota el modo en env.json y en las
notas de cada fila. Las corridas completas a escala del plan se ejecutan sin
--demo y producen evidencia publicable.

Simuladores: un módulo de prueba puede declarar `MOCKS = [...]` (p. ej.
["FakeController"]); sus filas se marcan real=false y con PUBLISH=1 el arnés
rechaza la corrida antes de tocar el laboratorio.
"""
import argparse
import csv
import datetime as dt
import fcntl
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEED_MAESTRA = 20261120
BOOTSTRAP_N = 10000
COLUMNAS = ["run_id", "prueba", "tarea", "commit", "repeticion", "condicion",
            "metrica", "valor", "unidad", "warmup", "real", "estado", "semilla",
            "inicio_utc", "fin_utc", "notas"]


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cargar_demo_profile() -> dict:
    ruta = os.path.join(ROOT, "bench", "demo_profile.json")
    with open(ruta) as f:
        return json.load(f)


class Ctx:
    def __init__(self, prueba: str, demo: bool, repeticiones: int = 10):
        self.prueba = prueba
        self.demo = demo
        self.repeticiones = repeticiones
        plan_ruta = os.path.join(ROOT, "bench", "plans", f"{prueba}.yml")
        import yaml
        with open(plan_ruta) as f:
            self.plan = yaml.safe_load(f)
        perfil_todo = _cargar_demo_profile().get(prueba, {})
        self.perfil_cfg = perfil_todo.get("demo", {}) if demo else perfil_todo.get("full", {})
        base = "evidence-demo" if demo else "evidence"
        self.dir = os.path.join(ROOT, base, prueba)
        os.makedirs(os.path.join(self.dir, "raw"), exist_ok=True)
        self.rows: list[dict] = []
        self.raw_rows: list[dict] = []
        self.rep = 0
        self.seed = 0
        self.condicion_actual = ""
        self.warmup_actual = 0
        self.commit = "sin-git-v0-demo"
        self.run_id = f"{prueba}-{int(time.time()) % 100000}"
        self._lease_fd = None
        self.errores: list[str] = []
        self.mocks: list[str] = []  # simuladores usados en la corrida (ctx.mocks = mod.MOCKS)

    # ---------- infra ----------
    def lease(self):
        ruta = os.path.join(ROOT, "runs", "lab", "lease.lock")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        self._lease_fd = open(ruta, "w")
        fcntl.flock(self._lease_fd, fcntl.LOCK_EX)  # bloquea hasta conseguirlo

    def release_lease(self):
        if self._lease_fd:
            fcntl.flock(self._lease_fd, fcntl.LOCK_UN)
            self._lease_fd.close()
            self._lease_fd = None

    def sh(self, cmd: list[str], timeout=120, check=True, capture=True, env=None):
        """Ejecuta un comando, lo registra en commands.log y devuelve el resultado.
        Al agotar el timeout se mata el GRUPO de procesos completo: sin esto, los
        hijos (nmap, iperf3) sobreviven al namespace muerto y ahogan la máquina."""
        t0 = time.monotonic()
        r = None
        try:
            r = subprocess.Popen(cmd, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                                 stderr=subprocess.PIPE, text=True, env=env,
                                 start_new_session=True)
            try:
                out, err = r.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(os.getpgid(r.pid), 15)
                try:
                    out, err = r.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(os.getpgid(r.pid), 9)
                    out, err = r.communicate()
                err = (err or "") + f"\nTIMEOUT {timeout}s"
                r.returncode = r.returncode or 124
            exito, out = r.returncode == 0, out or ""
        except Exception as e:
            exito, out, err = False, "", repr(e)
        dur = round(time.monotonic() - t0, 3)
        with open(os.path.join(self.dir, "commands.log"), "a") as f:
            f.write(f"[{utc()}] exit={0 if exito else 1} ({dur}s) {' '.join(cmd)}\n")
        if check and not exito:
            raise RuntimeError(f"comando falló ({' '.join(cmd)[:120]}): {err[:300]}")
        return out

    def netns_exec(self, ns: str, cmd: list[str], timeout=120, check=True):
        return self.sh(["sudo", "-E", "ip", "netns", "exec", f"lab-{ns}"] + cmd,
                       timeout=timeout, check=check)

    def reset_lab(self):
        env = dict(os.environ)
        env.setdefault("LAB_DEVICES", "20")
        r = subprocess.run(["sudo", "-E", "infra/lab.sh", "reset"], env=env, cwd=ROOT,
                           capture_output=True, text=True, timeout=240)
        with open(os.path.join(self.dir, "commands.log"), "a") as f:
            f.write(f"[{utc()}] exit={r.returncode} make reset-lab (LAB_DEVICES={env['LAB_DEVICES']})\n")
        if r.returncode != 0:
            raise RuntimeError(f"reset-lab falló: {r.stderr[:300]}")

    def perfil(self, clave: str = None, default=None):
        """Parámetro del perfil (demo o completo) de esta prueba."""
        if clave is None:
            return self.perfil_cfg
        return self.perfil_cfg.get(clave, default)

    @property
    def es_demo(self) -> bool:
        return self.demo

    # ---------- mediciones ----------
    def condiciones(self, lista) -> list:
        """Baraja el orden de las condiciones con la semilla de la repetición."""
        conds = list(lista)
        random.Random(self.seed).shuffle(conds)
        return conds

    def warmup(self):
        self.warmup_actual = 1

    def medir(self):
        """Marca el inicio de la fase medida (warmup=0)."""
        self.warmup_actual = 0

    def metrica(self, nombre, valor, unidad, condicion=None, notas=""):
        self.rows.append({
            "run_id": self.run_id, "prueba": self.prueba,
            "tarea": ",".join(self.plan.get("tareas", [])) if isinstance(self.plan.get("tareas"), list) else str(self.plan.get("tareas", "")),
            "commit": self.commit, "repeticion": self.rep,
            "condicion": condicion or self.condicion_actual,
            "metrica": nombre, "valor": valor, "unidad": unidad,
            "warmup": self.warmup_actual, "real": "false" if self.mocks else "true",
            "estado": "pendiente", "semilla": self.seed,
            "inicio_utc": self.rep_inicio_utc, "fin_utc": "", "notas": notas,
        })

    def raw(self, serie: str, filas: list[dict]):
        """Muestras crudas de la repetición actual (formato largo genérico)."""
        for f in filas:
            self.raw_rows.append({"repeticion": self.rep,
                                  "condicion": self.condicion_actual,
                                  "serie": serie, **f})

    def start_rep(self, k: int):
        self.rep = k
        self.seed = SEED_MAESTRA * 1000 + k
        self.condicion_actual = "base"
        self.warmup_actual = 0
        self.rep_inicio_utc = utc()
        self.rows = [r for r in self.rows if r["repeticion"] != k or r["estado"] != "pendiente"]

    def end_rep(self, estado: str = "ok"):
        for r in self.rows:
            if r["repeticion"] == self.rep and r["estado"] == "pendiente":
                r["estado"] = estado
                r["fin_utc"] = utc()
                if self.demo and "demo" not in r["notas"]:
                    r["notas"] = (r["notas"] + " " if r["notas"] else "") + "modo=demo"
        self._write_raw()

    def _write_raw(self):
        if not self.raw_rows:
            return
        campos = sorted({c for f in self.raw_rows for c in f})
        ruta = os.path.join(self.dir, "raw", f"{self.prueba}_rep{self.rep:02d}.csv")
        with open(ruta, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["repeticion", "condicion", "serie"] +
                               [c for c in campos if c not in ("repeticion", "condicion", "serie")])
            w.writeheader()
            w.writerows(self.raw_rows)
        self.raw_rows = []

    # ---------- salida ----------
    def cerrar(self, veredictos: dict | None = None):
        self._write_raw()
        self._write_results()
        resumen = self._write_summary()
        self._write_env()
        self._write_report(resumen, veredictos or {})
        self._write_manifest()
        return resumen

    def _write_results(self):
        ruta = os.path.join(self.dir, "results.csv")
        with open(ruta, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS)
            w.writeheader()
            w.writerows(self.rows)

    def _write_summary(self):
        grupos: dict[tuple, list] = {}
        for r in self.rows:
            if r["warmup"] == 1 or r["estado"] != "ok":
                continue  # el calentamiento y los fallos no entran en el resumen
            try:
                grupos.setdefault((r["condicion"], r["metrica"], r["unidad"]), []).append(float(r["valor"]))
            except (TypeError, ValueError):
                continue
        rng = random.Random(SEED_MAESTRA)
        filas = []
        for (cond, met, uni), vals in sorted(grupos.items()):
            vals = [v for v in vals if v == v]
            if not vals:
                continue
            q = statistics.quantiles(vals, n=4) if len(vals) >= 4 else [min(vals), max(vals)]
            medias_boot = []
            for _ in range(BOOTSTRAP_N):
                muestra = [rng.choice(vals) for _ in vals]
                medias_boot.append(statistics.median(muestra))
            medias_boot.sort()
            ic_lo = medias_boot[int(0.025 * BOOTSTRAP_N)]
            ic_hi = medias_boot[int(0.975 * BOOTSTRAP_N) - 1]
            filas.append({
                "prueba": self.prueba, "condicion": cond, "metrica": met, "unidad": uni,
                "n": len(vals),
                "mediana": round(statistics.median(vals), 6),
                "q1": round(q[0], 6), "q3": round(q[-1], 6),
                "iqr": round(q[-1] - q[0], 6),
                "media": round(statistics.fmean(vals), 6),
                "desv": round(statistics.stdev(vals), 6) if len(vals) > 1 else 0.0,
                "ic95_lo": round(ic_lo, 6), "ic95_hi": round(ic_hi, 6),
            })
        ruta = os.path.join(self.dir, "summary.csv")
        if filas:
            with open(ruta, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
        return filas

    def _write_env(self):
        def version(cmd):
            try:
                return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout.split("\n")[0]
            except Exception as e:
                return f"error: {e}"
        gobernador = ""
        try:
            with open("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor") as f:
                gobernador = f.read().strip()
        except Exception:
            pass
        try:
            reloj = subprocess.run(["bash", os.path.join(ROOT, "tools", "clock_check.sh")],
                                   capture_output=True, text=True, timeout=15).stdout.strip()
        except Exception:
            reloj = "desconocido"
        env = {
            "prueba": self.prueba, "modo": "demo" if self.demo else "completo",
            "perfil": self.perfil_cfg, "commit": self.commit,
            "kernel": platform.release(), "cpu": platform.processor() or platform.machine(),
            "cpus": os.cpu_count(), "gobernador": gobernador,
            "python": sys.version.split()[0],
            "ovs": version(["sudo", "ovs-vsctl", "--version"]),
            "suricata": version(["docker", "exec", "sdn-suricata", "suricata", "--version"]),
            "k6": version(["docker", "run", "--rm", "grafana/k6:latest", "version"]),
            "iperf3": version(["iperf3", "--version"]),
            "tcpreplay": version(["tcpreplay", "--version"]),
            "nmap": version(["nmap", "--version"]),
            "scapy": version([sys.executable, "-c", "import scapy; print(scapy.__version__)"]),
            "numpy": version([sys.executable, "-c", "import numpy; print(numpy.__version__)"]),
            "paho_mqtt": version([sys.executable, "-c", "import paho.mqtt as m; print(m.__version__)"]),
            "reloj": reloj, "semilla_maestra": SEED_MAESTRA,
            "hash_script": self._hash_script(),
            "plan_version": self.plan.get("version"), "plan_estado": self.plan.get("estado"),
        }
        with open(os.path.join(self.dir, "env.json"), "w") as f:
            json.dump(env, f, indent=1, ensure_ascii=False)

    def _hash_script(self) -> str:
        ruta = os.path.join(ROOT, "bench", "tests", f"{self.prueba}.py")
        try:
            return hashlib.sha256(open(ruta, "rb").read()).hexdigest()[:16]
        except FileNotFoundError:
            return "sin-script"

    def _write_report(self, resumen, veredictos):
        plan = self.plan
        lineas = [f"# Informe {self.prueba}: {plan.get('titulo', '')}", "",
                  f"- **Modo**: {'DEMO (ventanas reescaladas, no publicable)' if self.demo else 'completo'}",
                  f"- **Tareas**: {plan.get('tareas')}", f"- **Run**: {self.run_id}",
                  f"- **Repeticiones**: {self.repeticiones} (fallos conservados en el CSV)", "",
                  "## Métricas (mediana [IC95] de las repeticiones válidas)", ""]
        for fila in resumen:
            lineas.append(f"- `{fila['metrica']}` @ {fila['condicion']}: "
                          f"**{fila['mediana']}** [{fila['ic95_lo']}, {fila['ic95_hi']}] {fila['unidad']} (n={fila['n']})")
        lineas += ["", "## Criterios de aceptación del plan", ""]
        for criterio in plan.get("criterio_aceptacion", []):
            estado = veredictos.get(criterio, "no evaluado automáticamente")
            lineas.append(f"- [{'PASS' if estado is True else 'FAIL' if estado is False else 'INFO'}] {criterio}"
                          f"{'' if estado in (True, False) else f' → {estado}'}")
        if self.demo:
            lineas += ["", "## Desviaciones declaradas del modo demo", "",
                       "- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, "
                       "solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa."]
        with open(os.path.join(self.dir, "report.md"), "w") as f:
            f.write("\n".join(lineas) + "\n")

    def _write_manifest(self):
        ruta = os.path.join(self.dir, "manifest.sha256")
        with open(ruta, "w") as f:
            for base, _dirs, files in os.walk(self.dir):
                for nombre in sorted(files):
                    if nombre == "manifest.sha256":
                        continue
                    p = os.path.join(base, nombre)
                    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
                    f.write(f"{h}  {os.path.relpath(p, self.dir)}\n")


def _guarda_publicacion(mod, prueba: str):
    """PUBLISH=1 exige componentes reales: rechaza módulos que declaren MOCKS."""
    mocks = getattr(mod, "MOCKS", None) or []
    if os.environ.get("PUBLISH") == "1" and mocks:
        print(f"[{prueba}] PUBLISH=1 con MOCKS={list(mocks)}: corrida RECHAZADA; "
              f"solo componentes reales son publicables (bench/plans/README.md)",
              file=sys.stderr)
        raise SystemExit(1)


def correr(prueba: str, demo: bool, repeticiones: int = 10):
    """Ejecuta una prueba completa: 10 repeticiones, fallos conservados y repetidos aparte."""
    import importlib
    mod = importlib.import_module(f"bench.tests.{prueba}")
    _guarda_publicacion(mod, prueba)
    ctx = Ctx(prueba, demo, repeticiones)
    ctx.mocks = [str(m) for m in (getattr(mod, "MOCKS", None) or [])]
    ctx.lease()
    max_intentos = ctx.repeticiones + 2
    validas, intento = 0, 0
    try:
        while validas < ctx.repeticiones and intento < max_intentos:
            intento += 1
            ctx.start_rep(intento)
            try:
                if getattr(mod, "USA_LABORATORIO", False):
                    ctx.reset_lab()
                mod.run(ctx)
                ctx.end_rep("ok")
                validas += 1
            except Exception as e:
                ctx.end_rep("fallo")
                ctx.errores.append(f"rep{intento}: {e}")
                print(f"[{prueba}] rep {intento} FALLO (conservada): {e}", file=sys.stderr)
        veredictos = {}
        if hasattr(mod, "evaluar"):
            veredictos = mod.evaluar(ctx)
        resumen = ctx.cerrar(veredictos)
        print(f"[{prueba}] listo: {validas}/{ctx.repeticiones} válidas "
              f"({intento - validas} fallos conservados) → {ctx.dir}")
        return validas == ctx.repeticiones
    finally:
        ctx.release_lease()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prueba")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    import os
    reps = int(os.environ.get("BENCH_REPS", "10"))  # humo: BENCH_REPS=1
    ok = correr(args.prueba.upper(), args.demo, repeticiones=reps)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
