#!/usr/bin/env python3
"""check-evidence (regla 8): cada tarea entregada debe tener evidence/<tarea>/
completa (runbook, env.json, commands.log, raw/, results.csv, summary.csv,
report.md, manifest.sha256). Falla si falta cualquier archivo del esquema."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ESQUEMA = ["runbook.md", "README.md", "plan.yml", "env.json", "commands.log",
           "results.csv", "summary.csv", "report.md", "manifest.sha256"]


def main():
    droot = os.path.join(ROOT, "evidence")
    fallos = []
    if os.path.isdir(droot):
        for tarea in sorted(os.listdir(droot)):
            d = os.path.join(droot, tarea)
            if not os.path.isdir(d):
                continue
            for f in ESQUEMA:
                if not os.path.exists(os.path.join(d, f)):
                    fallos.append(f"evidence/{tarea}: falta {f}")
            if not os.path.isdir(os.path.join(d, "raw")) or not os.listdir(os.path.join(d, "raw")):
                fallos.append(f"evidence/{tarea}: raw/ vacío o inexistente")
    # la demo no exige el esquema completo pero sí los CSV y el informe
    droot_demo = os.path.join(ROOT, "evidence-demo")
    if os.path.isdir(droot_demo):
        for prueba in sorted(os.listdir(droot_demo)):
            d = os.path.join(droot_demo, prueba)
            if not os.path.isdir(d):
                continue
            for f in ("results.csv", "summary.csv", "report.md", "env.json"):
                if not os.path.exists(os.path.join(d, f)):
                    fallos.append(f"evidence-demo/{prueba}: falta {f}")
    if fallos:
        for f in fallos:
            print(f"FALLO check-evidence: {f}")
        sys.exit(1)
    print("check-evidence OK")


if __name__ == "__main__":
    main()
