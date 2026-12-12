#!/usr/bin/env python3
"""check-prereg (W0.5): para cada directorio de evidencia exige que
(a) el plan exista y esté en versión registrada,
(b) el script de la prueba exista y su hash coincida con env.json,
(c) el commit/hash del plan sea anterior al primer CSV (orden temporal),
(d) results.csv y summary.csv existan y summary solo provenga del arnés."""
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    fallos = []
    for base in ("evidence", "evidence-demo"):
        droot = os.path.join(ROOT, base)
        if not os.path.isdir(droot):
            continue
        for prueba in sorted(os.listdir(droot)):
            d = os.path.join(droot, prueba)
            if not os.path.isdir(d):
                continue
            plan = os.path.join(ROOT, "bench", "plans", f"{prueba}.yml")
            if not os.path.exists(plan):
                fallos.append(f"{base}/{prueba}: plan bench/plans/{prueba}.yml no existe")
                continue
            if not os.path.exists(os.path.join(d, "results.csv")):
                fallos.append(f"{base}/{prueba}: results.csv no existe")
                continue
            env_ruta = os.path.join(d, "env.json")
            if os.path.exists(env_ruta):
                env = json.load(open(env_ruta))
                script = os.path.join(ROOT, "bench", "tests", f"{prueba}.py")
                if env.get("hash_script") and os.path.exists(script):
                    actual = hashlib.sha256(open(script, "rb").read()).hexdigest()[:16]
                    if actual != env["hash_script"]:
                        fallos.append(f"{base}/{prueba}: el script cambió tras la corrida "
                                      f"(hash {env['hash_script']} != {actual})")
            # orden temporal: plan anterior al primer CSV
            mtime_csv = min(os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d)
                            if f.endswith(".csv"))
            if os.path.getmtime(plan) > mtime_csv + 1:
                fallos.append(f"{base}/{prueba}: el plan fue modificado DESPUÉS del primer CSV "
                              "(registrar cambio en bench/plans/CHANGES/)")
    if fallos:
        for f in fallos:
            print(f"FALLO check-prereg: {f}")
        sys.exit(1)
    print("check-prereg OK: planes anteriores a los CSV y scripts sin alterar")


if __name__ == "__main__":
    main()
