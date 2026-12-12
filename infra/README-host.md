# Host del laboratorio v0 (tarea A1)

Requisitos y ciclo de vida del host donde corre el laboratorio. El paso a paso
completo y los fallos conocidos están en `docs/runbook.md`; aquí solo lo
esencial del host.

## Precondiciones

- Linux dedicado (o VM), Docker con daemon activo, y privilegios `sudo`.
- Open vSwitch instalado y con módulo del kernel (`openvswitch`); OVS corre
  como **servicio del host**, no en contenedor (divergencia v0 documentada en
  `infra/docker-compose.yml` e `infra/spike-sdn.md`).
- Herramientas: `iperf3`, `tcpreplay`, `nmap`, `tshark`, `flock`, `ufw`.
- Python con venv en `.venv` y dependencias:
  `scapy paho-mqtt numpy pyyaml pandas jsonschema pytest`.
- Reloj sincronizado (`make clock`): las mediciones lo asumen.

## Instalación

```bash
# Debian/Ubuntu:
sudo apt-get install -y openvswitch-switch iperf3 tcpreplay nmap tshark ufw flock
sudo modprobe openvswitch
# Arch:
sudo pacman -S openvswitch iperf3 tcpreplay nmap tshark flock

python3 -m venv .venv
.venv/bin/pip install scapy paho-mqtt numpy pyyaml pandas jsonschema pytest
```

## Comprobación del host

```bash
make host-check        # bash infra/host-check.sh → termina en "host-check OK"
```

Comprueba docker (+ daemon), python3, iperf3, tcpreplay, nmap, tshark, flock,
el venv y los recursos. Sale con 0 solo si todo está.

## Firewall (ufw)

El host tiene `INPUT DROP`; el laboratorio abre solo la subred del lab:

- regla `sdn-lab-v0`: `ufw allow from 10.20.0.0/24` — la añade
  `infra/lab.sh bridge_up` en cada arranque (idempotente, `|| true`).
- No abrir ningún otro puerto por culpa del laboratorio; los namespaces no
  tienen ruta por defecto (`sudo -E infra/lab.sh egress-check` lo verifica).

## Ciclo de vida (requiere root; `sudo -E` preserva el entorno)

```bash
sudo infra/lab.sh reset          # down + borra runs/lab + up + mirror-on ("estado limpio")
sudo infra/lab.sh mirror-on      # espejo OVS (Mirror esp → mirhost) + Suricata (perfil ids)
sudo -E infra/lab.sh egress-check  # aislamiento: ningún namespace con ruta por defecto
sudo infra/lab.sh status         # contenedores, puertos br0, namespaces, controlador
sudo infra/lab.sh panic          # interruptor: baja todo y desconecta interfaces
```

Atajos: `make lab-up`, `make lab-down`, `make reset-lab`, `make mirror-on`,
`make mirror-off`, `make verify-egress`, `make status`, `make panic`.

`LAB_DEVICES=N` escala el número de dispositivos (por defecto 20; el inventario
`contracts/devices.yml` cubre hasta 100). Usar `sudo -E` para que el env llegue
al script: `sudo -E LAB_DEVICES=50 infra/lab.sh reset`.

Antes de `lab.sh up`: `docker compose -f infra/docker-compose.yml build
controller` (os-ken 5.0). Humo del laboratorio: `bash tools/smoke_lab.sh` →
`smoke-lab OK`.
