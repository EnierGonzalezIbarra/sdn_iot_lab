# Catálogo de ataques v0 (tareas C2–C4)

Fuente única de verdad: `attacks/attacks.py` (implementación) y `attacks/run.py`
(guarda). Este catálogo documenta qué existe, con qué flags y con qué límites;
no duplica lógica.

## Ejecución

```bash
# Desde el namespace del atacante (el laboratorio real):
sudo -E ip netns exec lab-atk "$REPO/.venv/bin/python" "$REPO/attacks/attacks.py" \
  --tipo escaneo --objetivo 10.20.0.12 --duracion 60 --variante default

# Mini-laboratorio dev/ (sin OVS): escaneo del catálogo con el simulador stdlib
docker compose -f dev/docker-compose.yml run --rm attacker \
  --objetivo 10.20.0.203 --puertos 80 --duracion 10 --timeout 0.1
```

Flags de `attacks/attacks.py`:

| Flag | Valores | Por defecto | Descripción |
| --- | --- | --- | --- |
| `--tipo` | `escaneo`, `mqtt_flood`, `slowloris` | (obligatorio) | ataque del catálogo |
| `--objetivo` | IP dentro de `10.20.0.0/24` | (obligatorio) | pasa por la guarda `validar_objetivo` |
| `--duracion` | segundos (float) | `60` | ventana de la ejecución |
| `--variante` | `default`, `reducida`, `lenta` | `default` | factor de `attacks/attacks.py:FACTORES` |
| `--gt` | ruta del ground truth | `runs/lab/ground_truth.jsonl` | fila que deja toda ejecución |

## Ataques base

| ataque | ficha | tasa nominal | detalle que deja en el ground truth |
| --- | --- | --- | --- |
| `escaneo` | SYN scan scapy de los puertos 1–500 del objetivo | ~150 pps (jitter incluido) | `paquetes`, `tasa_cfg` |
| `mqtt_flood` | 40 conexiones MQTT (QoS 0) publicando en `flood/telemetria` | ~200 publicaciones/s agregadas (5 qps × 40 conexiones) | `conexiones`, `publicaciones` |
| `slowloris` | 45 sockets HTTP parcialmente abiertos contra `:8080` | 45 sockets sostenidos | `sockets` |

Notas:

- `mqtt_flood` necesita un broker MQTT vivo en el objetivo (el `srv` del
  inventario, `10.20.0.200:1883`); `slowloris` necesita el HTTP de `:8080`.
- `escaneo` usa scapy `send()`: requiere root/`NET_RAW` en el namespace
  (`[HOST-ONLY]`).

## Variantes (C4)

| variante | factor | efecto |
| --- | --- | --- |
| `default` | 1.0 | tasas nominales de la tabla |
| `reducida` | 0.3 | tasa escalada a ~30 % con jitter mayor: genera menos alertas |
| `lenta` | 0.3 | alarga el escaneo: menos paquetes por ventana de detección |

Criterio C4 del plan: cada variante debe generar **menos alertas que su versión
por defecto, o se descarta**; T12 (`bench/tests/T12.py`, métrica `tasa_alertas`
pareada por repetición) lo mide en el host. Los factores viven solo en
`attacks/attacks.py:FACTORES`; `attacks/variants/` los re-exporta sin duplicar
nada (ver `attacks/variants/__init__.py`).

## Límites de seguridad (guarda `attacks/run.py`)

- **Rango:** solo `10.20.0.0/24`. `validar_objetivo()` lanza
  `ObjetivoFueraDeRango` y la ejecución aborta para cualquier otra IP (o IP no
  válida). Lo prueban VER (`verify/C2.sh`) y REV-SEG, y las pruebas puras
  `tests/controlplane/test_guard.py`.
- **Tasa:** `validar_tasa()` limita a `TASA_MAX_PPS = 5000` pps y nunca deja
  la tasa por debajo de 1.
- **Aislamiento:** los namespaces no tienen ruta por defecto;
  `sudo -E infra/lab.sh egress-check` comprueba que nada sale del laboratorio.
- **Interruptor:** `make panic` baja el laboratorio y desconecta interfaces;
  cualquier agente o persona puede activarlo.

## Ground truth (C2)

Toda ejecución añade una fila JSON a `--gt` (por defecto
`runs/lab/ground_truth.jsonl`), válida contra
`contracts/ground_truth.schema.json`:

| campo | tipo | notas |
| --- | --- | --- |
| `ts_inicio`, `ts_fin` | número | época Unix de la ejecución |
| `ataque` | enum | `escaneo`, `mqtt_flood`, `slowloris`, `arp_anomalo`, `replay`, `otro` |
| `variante` | string | `default`, `reducida`, `lenta`, … |
| `objetivo_ip` | string | debe cumplir `^10\.20\.0\.<0-255>$` |
| (+ detalle) | | `paquetes`/`tasa_cfg`, `conexiones`/`publicaciones` o `sockets` según el ataque |

`eval/label.py` consume esas filas como ventanas de ataque para etiquetar
flujos (C5/C6).

## Replay de malware (C3) — desactivado por defecto

`attacks/malware/replay.py` reproduce un PCAP **congelado y con licencia
aprobada** (por defecto `data/lab_v0.pcap`, tráfico sintético del laboratorio,
no malware real) y solo si `approvals/malware.yml` tiene `enabled: true` **y**
`signed_by` firmado por una persona (compuerta G2; por defecto rechazado).
Todo destino del PCAP pasa por la guarda `validar_objetivo` y cada ejecución
deja una fila de ground truth con `ataque: "replay"`.

```bash
# autoprpueba sin enviar paquetes ni usar malware real:
.venv/bin/python attacks/malware/replay.py --self-test
# replay real [HOST-ONLY]: requiere aprobación G2 + root/NET_ADMIN en el host:
.venv/bin/python attacks/malware/replay.py --pcap data/lab_v0.pcap --iface feedhost
```
