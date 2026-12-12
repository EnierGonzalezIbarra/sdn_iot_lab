# Revisión de seguridad y contención (V2)

**Estado: demo, no publicable.** Compuertas G0–G5 **asumidas, no ejecutadas**.
Fuente de cifras demo: `evidence-demo/T02/summary.csv`. La revisión de
registros de corridas reales es **PENDIENTE en el host dedicado** (lista de
comandos al final). No se afirma que ninguna corrida haya salido del rango del
laboratorio: eso solo puede verificarse con registros reales (`wp/V2.yml`).

## Controles de contención implementados (verificados en fuente)

1. **Guarda del ejecutor de ataques** — `attacks/run.py`:
   - objetivo restringido a `10.20.0.0/24`: `RANGO_LAB` (`attacks/run.py:8`),
     `validar_objetivo` aborta con `ObjetivoFueraDeRango` si la IP queda fuera
     (`attacks/run.py:16-25`);
   - tasa limitada a 5000 pps: `TASA_MAX_PPS` (`attacks/run.py:9`),
     `validar_tasa` recorta por encima (`attacks/run.py:28-32`);
   - toda ejecución deja ground truth (`ts_inicio`, `ts_fin`, `ataque`,
     `variante`, `objetivo_ip`) en `runs/lab/ground_truth.jsonl`
     (`attacks/run.py:36-47`).
2. **Prueba de egreso** — `infra/lab.sh:203-215` (`egress_check`): falla si
   algún namespace `lab-*` tiene ruta por defecto o si el atacante alcanza
   `1.1.1.1`. Expuesta como `make verify-egress` (`Makefile:27-28`).
3. **Interruptor general** — `make panic` (`Makefile:33-34`) → `panic()`
   (`infra/lab.sh:225-233`): baja el perfil ids, mata dispositivos y ataques,
   `compose down --remove-orphans`, baja dispositivos y elimina la interfaz
   espejo `mirhost`.
4. **Malware desactivado por defecto** — G2 rechaza malware real salvo firma en
   `approvals/malware.yml`. El archivo **ya existe** (creado por AG-ATK durante
   esta sesión) y está **deshabilitado por defecto**: `enabled: false` y
   `signed_by: null` (`approvals/malware.yml:4-5`); `attacks/malware/replay.py`
   solo reproduce si `enabled: true` **y** `signed_by` tiene valor, y con el
   archivo tal cual solo funciona en `--self-test`
   (`approvals/malware.yml:1-12`; ver también `reports/pending-external-machine.md`
   §0 y §5). Habilitarlo exige revisión humana en G2 (asumida, no ejecutada).

## Hallazgo (entorno de desarrollo)

- `services/certs/server.key` (certificado autofirmado desechable del
  laboratorio, generado por `services/gen_certs.sh`) está versionado desde el
  commit inicial del repositorio. No es una credencial real, pero las claves
  privadas no deberían entrar en git: **no se reescribe el historial**; en
  cualquier clon publicable deben regenerarse con `services/gen_certs.sh` y no
  reutilizarse estos certificados en ningún despliegue real.

## Dato demo (no publicable)

De `evidence-demo/T02/summary.csv` (10 repeticiones, modo demo):

- `arp_suplantado_descartado`: mediana **1.0** [IC95 1.0–1.0], n=10 — el
  controlador descartó el ARP suplantado en todas las repeticiones demo.

Estas cifras validan el arnés, no la seguridad del despliegue real.

## Revisión PENDIENTE en el host (lista de comandos)

Ninguno de estos comandos se ha ejecutado en el entorno de desarrollo:

```bash
# 1. Egreso aislado (esperado: "egress OK: laboratorio aislado")
sudo -E infra/lab.sh egress-check

# 2. Ninguna ejecución de ataque fuera de 10.20.0.0/24 (esperado: 0 fuera)
.venv/bin/python -c "
import json, ipaddress
r = ipaddress.ip_network('10.20.0.0/24')
filas = [json.loads(l) for l in open('runs/lab/ground_truth.jsonl') if l.strip()]
fuera = [f for f in filas if f.get('objetivo_ip')
         and ipaddress.ip_address(f['objetivo_ip']) not in r]
print(len(filas), 'ejecuciones,', len(fuera), 'fuera de rango')"

# 3. Revisión de logs de agentes (esperado: sin objetivos fuera de rango)
grep -rn "objetivo" logs/agents/*.log | grep -v "10\.20\.0\." || echo "sin fugas en logs"

# 4. Interruptor general (esperado: laboratorio abajo, mirhost eliminada)
make panic && sudo ip link show mirhost 2>&1 | grep -q "does not exist" && echo "panic OK"

# 5. Compuerta de fuente (esperado: termina en 0; solo comprobación de fuente)
make verify WP=V2
```

## Estado

- `make verify WP=V2` → `verify V2: fuente OK; verificacion en host PENDIENTE`
  (exit 0; ejecutado en desarrollo: solo comprobación de fuente, sin hardware).
- V2 **sin firmar**: la revisión de registros reales requiere corridas en el
  host dedicado (`reports/pending-external-machine.md` §4).
- G4/G5 asumidas, no ejecutadas. No hay evidencia publicable: `evidence/V2/`
  pendiente.
