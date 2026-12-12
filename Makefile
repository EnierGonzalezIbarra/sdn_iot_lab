# Laboratorio SDN v0 — Makefile raíz
SHELL := /bin/bash
PY := .venv/bin/python

.PHONY: host-check lab-up lab-down reset-lab mirror-on mirror-off verify-egress \
        test-contracts check-prereg check-evidence smoke smoke-lab bench demo \
        run-all-demo verify panic status clock

host-check:
	bash infra/host-check.sh

lab-up:
	sudo infra/lab.sh up

lab-down:
	sudo infra/lab.sh down

reset-lab:
	sudo infra/lab.sh reset

mirror-on:
	sudo infra/lab.sh mirror-on

mirror-off:
	sudo infra/lab.sh mirror-off

verify-egress:
	sudo infra/lab.sh egress-check

status:
	sudo infra/lab.sh status

panic:
	sudo infra/lab.sh panic

test-contracts:
	$(PY) tools/test_contracts.py

# Una prueba del catálogo: make bench T=T02 (perfil completo) | make demo T=T02 (demo)
bench: ; $(PY) -m bench.lib.harness $(T)
demo: ; $(PY) -m bench.lib.harness $(T) --demo

# Suite demo completa (T00..T15 en orden, con lease y registro)
run-all-demo:
	bash bench/run_all_demo.sh

# Verificación de una tarjeta: make verify WP=X1
verify: ; bash verify/$(WP).sh

check-prereg:
	$(PY) bench/lib/check_prereg.py

check-evidence:
	$(PY) bench/lib/check_evidence.py

smoke: smoke-lab
smoke-lab:
	bash tools/smoke_lab.sh

clock:
	bash tools/clock_check.sh

# ---------- W0.5: objetivos de desarrollo (sin laboratorio) ----------
.PHONY: test lease ml-env dev-up services-check smoke-response check-all

# Pruebas de contrato y simuladores + compilación de todo el código fuente.
# No tocan el laboratorio; en CI corren sin hardware (ver .github/workflows/ci.yml).
test:
	$(PY) -m pytest -q tests/contracts tests/fakes
	$(PY) -m compileall -q bench tools tests controller sensor attacks

# Arriendo exclusivo del laboratorio: make lease CMD='sudo infra/lab.sh up'
# (mismo lock que usa el arnés: runs/lab/lease.lock; nunca dos suites a la vez).
lease:
	@test -n "$(CMD)" || { echo "uso: make lease CMD='sudo infra/lab.sh up'"; exit 1; }
	@mkdir -p runs/lab
	flock runs/lab/lease.lock bash -c "$(CMD)"

# Entorno Python del laboratorio: venv + dependencias de medición y pruebas.
ml-env:
	python3 -m venv .venv
	.venv/bin/pip install scapy paho-mqtt numpy pyyaml jsonschema pytest

# Servicios de desarrollo (dispositivos y atacante sintéticos; ver dev/).
dev-up:
	docker compose -f dev/docker-compose.yml up -d

# Comprobación de servicios del laboratorio (script de la tarjeta A5).
services-check:
	bash infra/services/services_check.sh

# [HOST-ONLY] inundación MQTT -> decisión, caducidad de la regla y vecino intacto.
# Requiere laboratorio activo (sudo infra/lab.sh up); no corre sin OVS/NET_ADMIN.
smoke-response:
	bash tools/smoke_response.sh

# Agregado: todo lo verificable sin host dedicado + verify de las tarjetas toy.
check-all:
	$(MAKE) test
	$(MAKE) test-contracts
	$(MAKE) verify WP=X1
	$(MAKE) verify WP=X2
	$(MAKE) check-prereg
	$(MAKE) check-evidence
