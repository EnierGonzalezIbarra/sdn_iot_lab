# Spike SDN: decisión de plataforma (tarea A2, compuerta G1)

Registro de la decisión que tomó G1 para la v0 y de lo que queda pendiente de
ejecutar en el host dedicado. Los hechos externos se cierran en
`docs/verified-facts.md` con la salida del comando que los demuestra; mientras
tanto, nada de esto se da por probado.

## Decisión v0: OVS en el host + namespaces (en vez de containerlab + KVM)

El plan original (ola 1, A2/A3) propuso containerlab + Open vSwitch + KVM.
La v0 demo usa **Open vSwitch como servicio del host + Linux network
namespaces + veth hacia `br0`**, con los servicios en Docker
(`infra/docker-compose.yml`). Motivos:

1. No hay imagen mantenida de OVS en Docker Hub; meter OVS en contenedor
   añade fricción sin beneficio para una demo.
2. KVM/virtuación anidada no existe en el contenedor de desarrollo; los
   namespaces dan la misma semántica de datapath (puente OpenFlow13, espejo
   `select_all`, microsegmentación) con huella mínima.
3. El resultado cabe en el portátil del usuario y es reproducible desde un
   clon (`docs/runbook-demo.md`).

La divergencia está declarada en `infra/docker-compose.yml` y en
`reports/pending-external-machine.md`. La ruta publicable (containerlab + KVM,
10/50/100 dispositivos con perfiles reales) sigue abierta para las corridas
del host; G1 elige plataforma con este registro delante.

## Controlador: os-ken 5.0

- `controller/run.py` → `AppManager.run_apps(["controller"])`; aplicación
  estilo Ryu (`set_ev_cls`, `CONFIG_DISPATCHER`/`MAIN_DISPATCHER`).
- OF1.3: `SdnController.OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]`; `br0` con
  `protocols=OpenFlow13` y `disable-in-band=true`; controlador en
  `tcp:127.0.0.1:6653`.
- API REST de mitigación en `127.0.0.1:8081` (`/mitigar`, `/health`,
  `/stats/ports`) con cookies por acción (ver `controller/controller.py`).

## fail_mode=secure

`ovsc set Bridge br0 fail_mode=secure` en `infra/lab.sh bridge_up`. Porqué: el
plan (H1 de T14) exige que **las reglas instaladas sobrevivan al fallo del
controlador**; el modo por defecto purga la tabla al perder la conexión.
Aserción estática en `tests/controlplane/test_failure_scenarios.py`; la
medición (T14) es [HOST-ONLY].

## Pendiente de ejecutar en host

Estos checks del spike **no se han ejecutado** (no hay OVS/NET_ADMIN en este
entorno); van marcados `pendiente de ejecutar en host` hasta cerrarse en
`docs/verified-facts.md`:

- [ ] `pendiente de ejecutar en host`: soporte de medidores (meter) en OVS —
  la acción `tasa` del controlador usa `OFPMeterMod` (OFPMeterBandDrop);
  comprobar creación/borrado y efecto real (T07, A9).
- [ ] `pendiente de ejecutar en host`: compatibilidad OF1.3 de os-ken 5.0 con
  aplicaciones estilo Ryu (negociación de versión, `packet_in` a 100/s sin
  errores; T02).
- [ ] `pendiente de ejecutar en host`: pérdida del espejo OVS
  (`Mirror select_all=true` → mirhost) frente a Suricata a 1k/10k/50k pps (T05).
- [ ] `pendiente de ejecutar en host`: hash de reglas Suricata estable tras
  reiniciar el contenedor (A6; ver `infra/suricata/check_rules.sh`).
- [ ] `pendiente de ejecutar en host`: `fail_mode=secure` conserva los flujos
  instalados cuando el controlador cae (T14).
