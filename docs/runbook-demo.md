# Runbook demo del laboratorio SDN v0

Pasos para reproducir la demostración desde una copia limpia del repositorio.
`$REPO` es la ruta de la copia (el ejecutor sin contexto sustituye la variable).

## Requisitos previos

Docker con daemon activo, Open vSwitch instalado en el host, iperf3/tcpreplay/nmap,
ufw activo (el laboratorio añade su regla), Python 3 con venv.

## Pasos

```sh
cd $REPO
python3 -m venv .venv
.venv/bin/pip install -q scapy paho-mqtt numpy pyyaml
docker compose -f infra/docker-compose.yml build controller
sudo infra/lab.sh reset
sudo infra/lab.sh mirror-on
sudo -E infra/lab.sh egress-check
bash tools/smoke_lab.sh
.venv/bin/python tools/test_contracts.py
```

## Resultado esperado

`smoke_lab.sh` termina en 0 imprimiendo "smoke-lab OK": un dispositivo alcanza al
broker, la microsegmentación bloquea device→device y un escaneo genera alerta en
eve.json. `lab.sh status` muestra los contenedores y `is_connected: true`.

## Limpieza

```sh
sudo infra/lab.sh down
```
