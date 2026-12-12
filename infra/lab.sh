#!/usr/bin/env bash
# Laboratorio SDN v0 sobre namespaces + OVS en Docker. Requiere root (sudo).
# Subcomandos granulares para que las pruebas cronometren fases por separado.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="docker compose -f $ROOT/infra/docker-compose.yml"
SUB="10.20.0"
NSPFX="lab-"
LAB_DEVICES="${LAB_DEVICES:-20}"

# OVS corre como servicio del host (no hay imagen mantenida de OVS en Docker Hub;
# divergencia v0 documentada). El resto de componentes van en Docker.
ovsc() { sudo ovs-vsctl "$@"; }
ofctl() { sudo ovs-ofctl "$@"; }
log() { echo "[lab $(date -u +%H:%M:%S)] $*"; }

dev_ip() { echo "$SUB.$((11 + $1))"; }
dev_mac() { printf '02:00:00:00:00:%02x' $((11 + $1)); }

compose_up() { $COMPOSE up -d controller mqtt httpd iperf3srv; }
compose_ids_up() { $COMPOSE --profile ids up -d suricata; }
compose_ids_down() { $COMPOSE --profile ids rm -sf suricata 2>/dev/null || true; }

wait_ovs() {
  for i in $(seq 1 30); do
    ovsc show >/dev/null 2>&1 && return 0
    sleep 1
  done
  # reintento: puede que el servicio no estuviera arrancado
  sudo /usr/share/openvswitch/scripts/ovs-ctl --system-id=random start >/dev/null 2>&1 || true
  for i in $(seq 1 15); do
    ovsc show >/dev/null 2>&1 && return 0
    sleep 1
  done
  echo "ovsdb no responde" >&2; return 1
}

bridge_up() {
  sudo modprobe openvswitch 2>/dev/null || true
  # El firewall del host (ufw, INPUT DROP) debe dejar pasar el tráfico del lab;
  # regla limitada a la subred del laboratorio, documentada en el runbook.
  sudo ufw allow from "$SUB.0/24" comment 'sdn-lab-v0' >/dev/null 2>&1 || true
  wait_ovs
  ovsc --may-exist add-br br0
  ovsc set bridge br0 protocols=OpenFlow13 other_config:disable-in-band=true
  # el plan (H1 de T14) exige que las reglas instaladas sobrevivan al fallo del
  # controlador: fail_mode=secure conserva la tabla (el modo por defecto la purga)
  ovsc set Bridge br0 fail_mode=secure
  ovsc set-controller br0 tcp:127.0.0.1:6653
  # Puertos: srv (broker en el host), atacante, honeypot
  _mk_veth srvhost srvovs
  sudo ip addr add $SUB.200/24 dev srvhost 2>/dev/null || true
  sudo ip link set srvhost address 02:00:00:00:00:c8
  sudo ip link set srvhost up
  ovsc --may-exist add-port br0 srvovs
  _mk_ns atk 66
  ovsc --may-exist add-port br0 atkovs
  _mk_ns hp 201
  ovsc --may-exist add-port br0 hpovs
}

_mk_veth() {
  local a="$1" b="$2"
  sudo ip link del "$a" 2>/dev/null || true
  sudo ip link add "$a" type veth peer name "$b"
  sudo ip link set "$b" up
}

_mk_ns() {
  # _mk_ns <nombre> <último octeto>: crea ns lab-<nombre> con veth y su IP/MAC del inventario
  local name="$1" last="$2"
  sudo ip netns del "${NSPFX}$name" 2>/dev/null || true
  sudo ip netns add "${NSPFX}$name"
  _mk_veth "${name}h" "${name}ovs"
  sudo ip link set "${name}h" netns "${NSPFX}$name"
  sudo ip netns exec "${NSPFX}$name" ip link set lo up
  sudo ip netns exec "${NSPFX}$name" ip link set "${name}h" address "02:00:00:00:00:$(printf '%02x' "$last")"
  sudo ip netns exec "${NSPFX}$name" ip addr add "$SUB.$last/24" dev "${name}h"
  sudo ip netns exec "${NSPFX}$name" ip link set "${name}h" up
}

devices_up() {
  for i in $(seq 0 $((LAB_DEVICES - 1))); do
    local name="dev$(printf '%02d' "$i")"
    sudo ip netns del "${NSPFX}$name" 2>/dev/null || true
    sudo ip netns add "${NSPFX}$name"
    local h="d${i}h" o="d${i}ovs"
    sudo ip link del "$h" 2>/dev/null || true
    sudo ip link add "$h" type veth peer name "$o"
    sudo ip link set "$h" netns "${NSPFX}$name"
    sudo ip netns exec "${NSPFX}$name" ip link set lo up
    sudo ip netns exec "${NSPFX}$name" ip link set "$h" address "$(dev_mac "$i")"
    sudo ip netns exec "${NSPFX}$name" ip addr add "$(dev_ip "$i")/24" dev "$h"
    sudo ip netns exec "${NSPFX}$name" ip link set "$h" up
    sudo ip link set "$o" up
    ovsc --may-exist add-port br0 "$o"
  done
  log "creados $LAB_DEVICES dispositivos (10.20.0.11-$(dev_ip $((LAB_DEVICES-1))))"
}

devices_down() {
  sudo pkill -f "devices/device.py" 2>/dev/null || true
  sudo pkill -f "attacks/" 2>/dev/null || true
  sudo pkill -f "sensor/sensor.py" 2>/dev/null || true
  sleep 0.5
  for i in $(seq 0 99); do
    sudo ip netns del "${NSPFX}dev$(printf '%02d' "$i")" 2>/dev/null || true
    sudo ip link del "d${i}h" 2>/dev/null || true
    sudo ip link del "d${i}ovs" 2>/dev/null || true
  done
  for n in atk hp srv; do
    sudo ip netns del "${NSPFX}$n" 2>/dev/null || true
    sudo ip link del "${n}h" 2>/dev/null || true
    sudo ip link del "${n}ovs" 2>/dev/null || true
  done
}

mirror_on() {
  _mk_veth mirhost mirovs
  sudo ip link set mirhost promisc on up
  ovsc --may-exist add-port br0 mirovs
  local puuid
  puuid=$(ovsc get Port mirovs _uuid | tr -d '"')
  if ! ovsc get Mirror esp _uuid >/dev/null 2>&1; then
    ovsc -- --id=@m create Mirror name=esp select_all=true output_port="$puuid" \
      -- add Bridge br0 mirrors @m
  else
    ovsc set Mirror esp select_all=true output_port="$puuid"
  fi
  local of
  of=$(ovsc get Interface mirovs ofport | tr -d '"')
  mkdir -p "$ROOT/runs/lab/suricata"
  compose_ids_up
  log "espejo activo (puerto $of) + Suricata arrancado"
}

mirror_off() {
  compose_ids_down
  ovsc clear Bridge br0 mirrors 2>/dev/null || true
  sudo ip link del mirhost 2>/dev/null || true
  log "espejo desactivado"
}

wait_ctl() {
  for i in $(seq 1 60); do
    if ovsc show 2>/dev/null | grep -q "is_connected: true"; then return 0; fi
    sleep 1
  done
  echo "controlador no conectó en 60 s" >&2; return 1
}

wait_ping() {
  # Matriz: cada dispositivo debe alcanzar al broker (2 intentos por dispositivo)
  local deadline=$((SECONDS + 420))  # escala 100: el barrido secuencial necesita varios minutos
  while [ $SECONDS -lt $deadline ]; do
    local ok=0
    for i in $(seq 0 $((LAB_DEVICES - 1))); do
      if sudo ip netns exec "${NSPFX}dev$(printf '%02d' "$i")" ping -c1 -W1 "$SUB.200" >/dev/null 2>&1; then
        ok=$((ok + 1))
      fi
    done
    [ "$ok" -eq "$LAB_DEVICES" ] && return 0
    sleep 2
  done
  echo "matriz de ping incompleta ($ok/$LAB_DEVICES en 180 s)" >&2; return 1
}

up() {
  # Orden: primero la IP de servicios (bridge_up), luego los contenedores que
  # enlazan a ella, después los dispositivos y la espera del controlador.
  bridge_up
  compose_up
  devices_up
  wait_ctl
  wait_ping
  egress_check
  log "laboratorio arriba: $LAB_DEVICES dispositivos + srv + atk + hp"
}

down() {
  compose_ids_down 2>/dev/null || true
  sudo pkill -f "devices/device.py" 2>/dev/null || true
  sudo pkill -f "sensor/sensor.py" 2>/dev/null || true
  $COMPOSE down --remove-orphans 2>/dev/null || true
  docker rm -sf sdn-iperf3 2>/dev/null || true
  sudo ovs-vsctl --if-exists del-br br0 2>/dev/null || true
  sudo ip link del mirhost 2>/dev/null || true
  devices_down
  log "laboratorio abajo"
}

reset() {
  down
  rm -rf "$ROOT/runs/lab"
  mkdir -p "$ROOT/runs/lab"
  chown -R "${SUDO_UID:-1000}:${SUDO_GID:-1000}" "$ROOT/runs" || true
  up
  mirror_on
  chown -R "${SUDO_UID:-1000}:${SUDO_GID:-1000}" "$ROOT/runs" || true
  log "estado limpio"
}

egress_check() {
  # Aislamiento: sin ruta por defecto y sin salida a Internet desde los namespaces
  local bad=0
  for ns in $(sudo ip netns list | awk -F: '/^lab-/ {print $1}'); do
    if sudo ip netns exec "$ns" ip route show default 2>/dev/null | grep -q default; then
      echo "FUGA: $ns tiene ruta por defecto"; bad=1
    fi
  done
  if sudo ip netns exec "${NSPFX}atk" ping -c1 -W1 1.1.1.1 >/dev/null 2>&1; then
    echo "FUGA: el atacante alcanzó 1.1.1.1"; bad=1
  fi
  [ "$bad" -eq 0 ] && { log "egress OK: laboratorio aislado"; return 0; }
  return 1
}

status() {
  echo "== contenedores =="; $COMPOSE ps --format "table {{.Name}}\t{{.Status}}" 2>/dev/null || true
  echo "== puertos br0 =="; ovsc show 2>/dev/null | head -40 || true
  echo "== namespaces =="; sudo ip netns list | head -10; echo "(...)"
  echo "== controlador =="; ovsc show 2>/dev/null | grep -E "Controller|is_connected" | head -3 || echo "sin conexión"
}

panic() {
  compose_ids_down 2>/dev/null || true
  sudo pkill -f "devices/device.py" 2>/dev/null || true
  sudo pkill -f "attacks/" 2>/dev/null || true
  $COMPOSE down --remove-orphans 2>/dev/null || true
  devices_down
  sudo ip link del mirhost 2>/dev/null || true
  log "PANIC: laboratorio bajado e interfaces desconectadas"
}

case "${1:-}" in
  up) up ;;
  compose-up) compose_up ;;
  bridge-up) bridge_up ;;
  devices-up) devices_up ;;
  wait-ctl) wait_ctl ;;
  wait-ping) wait_ping ;;
  mirror-on) mirror_on ;;
  mirror-off) mirror_off ;;
  down) down ;;
  reset) reset ;;
  status) status ;;
  egress-check) egress_check ;;
  panic) panic ;;
  *) echo "uso: lab.sh {up|reset|down|status|compose-up|bridge-up|devices-up|wait-ctl|wait-ping|mirror-on|mirror-off|egress-check|panic} (LAB_DEVICES=N para escalar)" >&2; exit 2 ;;
esac
