#!/usr/bin/env bash
# Verificación de la tarjeta X2 (toy): los planes pre-registrados parsean y exigen 10 repeticiones.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
.venv/bin/python - <<'PY'
import yaml, glob, sys
planes = glob.glob("bench/plans/T*.yml")
assert len(planes) == 16, f"se esperaban 16 planes, hay {len(planes)}"
for p in planes:
    d = yaml.safe_load(open(p))
    assert d["protocolo"]["repeticiones"] == 10, f"{p}: repeticiones != 10"
    assert "criterio_aceptacion" in d and "analisis_estadistico" in d, p
print("16 planes pre-registrados OK (10 repeticiones, criterios y análisis presentes)")
PY
