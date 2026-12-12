# Contratos del laboratorio v0 (W0.2)

Los contratos son la única fuente compartida de formatos entre agentes. El
inventario (`devices.yml`/`devices.json`) es la verdad de microsegmentación y
no se edita aquí sin un cambio registrado. El resto de esquemas son
**draft-07** y tienen un ejemplo válido en `examples/`:

| Esquema | Qué valida | Productor / consumidor |
| --- | --- | --- |
| `flow.schema.json` | flujo extraído del PCAP | `data/features.py` → ML y T09 |
| `alert.schema.json` | alerta EVE de Suricata | Suricata → `sensor/eve_feed.py` → A7/A8 |
| `ground_truth.schema.json` | ejecución de ataque | `attacks/run.py` → T11/T12/T13 |
| `decision.schema.json` | decisión de la política | `sensor/policy.py` → T07/T11, G3 |
| `ofstats.schema.json` | contadores de `/stats/ports` | controlador → `sensor/ofstats.py` (B8) |

`openapi-controller.yaml` (OpenAPI 3.0) describe `/mitigar`, `/stats/ports` y
`/stats/flows`. `time-rule.md` fija epoch / UTC / monotonic. Los simuladores
(`tests/fakes/fake_controller.py`, `tools/fake_controller.py`) sirven las mismas
rutas y generan ejemplos sintéticos de EVE, flujos y estadísticas: con
`PUBLISH=1` el arnés se niega a usarlos.

## Validar

```bash
make test-contracts          # inventario MAC↔IP + todos los ejemplos con jsonschema
make test                    # pytest de contratos y simuladores, sin laboratorio
```

Si `jsonschema` no está instalado, `tools/test_contracts.py` avisa y omite solo
la validación de ejemplos; las comprobaciones del inventario siguen ejecutándose
y fallando en rojo si hace falta.

## Cambios

Un cambio de formato no se escribe directamente: se propone en
`contracts/CHANGES/<n>.md`, lo aprueba ORQ, sube la versión del esquema y se
actualizan las tarjetas afectadas. Ver `contracts/CHANGES/README.md`.
