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
