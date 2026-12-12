#!/usr/bin/env bash
# Verificación de la tarjeta X1 (toy): contratos válidos y Python del arnés.
set -euo pipefail
cd /home/enier/Projects/sdn
.venv/bin/python tools/test_contracts.py
.venv/bin/python -c "import yaml, json; print('contratos y librerías OK')"
