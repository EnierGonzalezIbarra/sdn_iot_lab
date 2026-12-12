# Runbook del laboratorio SDN v0 (demostración)

Este runbook reproduce la demostración completa en otro momento. El perfil
**completo** de cada prueba (ventanas de 60 s a 1 h según plan) se ejecuta sin
la bandera `--demo`; el perfil **demo** reescala las ventanas según
`bench/demo_profile.json` y sirve para validar el pipeline en minutos.

## Requisitos

- Docker con daemon activo (controlador, MQTT, HTTP, iperf3 y Suricata en contenedores).
- Open vSwitch instalado en el host (`pacman -S openvswitch`) y módulo `openvswitch`.
- `iperf3`, `tcpreplay`, `nmap` en el host (corren dentro de namespaces).
- ufw activo: el laboratorio añade `allow from 10.20.0.0/24` (regla `sdn-lab-v0`).
- Python 3.14 con venv: `python -m venv .venv && .venv/bin/pip install scapy paho-mqtt numpy pyyaml`.

## Arranque desde cero

```bash
cd "$REPO"   # ruta del clon; defínela antes, p. ej. REPO=/workspaces/sdn_iot_lab
bash infra/host-check.sh                       # Docker, OVS, herramientas, venv
python infra/gen_devices.py                    # (opcional) regenera el inventario
docker compose -f infra/docker-compose.yml build controller
sudo infra/lab.sh reset                        # baja, limpia runs/lab, sube todo
sudo infra/lab.sh mirror-on                    # espejo + Suricata
sudo -E infra/lab.sh egress-check              # aislamiento: sin salida a Internet
bash tools/smoke_lab.sh                        # ping al broker, microseg, alerta de escaneo
```

`lab.sh reset` tarda ~30 s y termina con `estado limpio`. El estado de los
contenedores se consulta con `sudo infra/lab.sh status`.

## Ejecutar las pruebas

```bash
# Prueba individual, perfil completo (ventanas del plan; T11/T12/T13 ~1-3 h por repetición):
.venv/bin/python -m bench.lib.harness T02

# Prueba individual en modo demostración (ventanas reescaladas; la más larga tarda ~10 min):
.venv/bin/python -m bench.lib.harness T02 --demo

# Suite demo completa (T00..T15, ~1-2 h):
bash bench/run_all_demo.sh
```

Cada corrida escribe `evidence-demo/<prueba>/` (demo) o `evidence/<prueba>/`
(completa) con: `results.csv` (formato largo, una fila por métrica y repetición),
`raw/<prueba>_repNN.csv` (muestras crudas), `summary.csv` (mediana, IQR, media,
desviación e IC95 por bootstrap, generado por script), `env.json`, `commands.log`,
`report.md` y `manifest.sha256`. Las corridas demo **no son publicables**: sirven
para validar el arnés; las cifras del artículo salen solo de `evidence/`.

## Reglas que el arnés impone

- Lease exclusivo (`flock` en `runs/lab/lease.lock`): ninguna prueba concurrente.
- `make reset-lab` (aquí `lab.sh reset`) antes de cada repetición.
- 10 repeticiones por condición (o `BENCH_REPS=N` para humo); las fallidas se
  conservan con `estado=fallo` y se repiten aparte.
- Orden de condiciones barajado con semilla derivada de la maestra 20261120,
  registrada en cada fila del CSV.
- `check-prereg` exige que el plan y el script no hayan cambiado tras la corrida.

## Parada y limpieza

```bash
sudo infra/lab.sh down      # baja laboratorio (contenedores, namespaces, veths)
make panic                  # parada general: baja todo y desconecta interfaces
```

## Fallos conocidos

| Síntoma | Diagnóstico | Remedio |
| --- | --- | --- |
| `controlador no conectó en 60 s` | `sudo ovs-vsctl show` sin `is_connected` | `docker logs sdn-controller`; reiniciar contenedor |
| MQTT/HTTP timeout desde namespaces | firewall del host | `sudo ufw allow from 10.20.0.0/24` |
| Sin alertas de Suricata | `runs/lab/suricata/stats.log` sin `capture.kernel_packets` creciendo | `sudo infra/lab.sh mirror-on`; verificar `docker logs sdn-suricata` |
| `reset-lab falló: File exists` | procesos vivos en namespaces | `sudo pkill -f devices/device.py` y reintentar |
| T02 con errores 100 % | flujos del warmup absorbiendo la ventana | ya corregido (`del-flows cookie=0x100` entre fases) |
