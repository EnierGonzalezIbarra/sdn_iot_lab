#!/usr/bin/env python3
"""Herramientas de generación/tráfico que corren DENTRO de un namespace (root).
Cada subcomando imprime JSONL en stdout para que el arnés lo parsee."""
import argparse
import glob
import json
import os
import socket
import ssl
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.chdir(ROOT)
sys.path.insert(0, ROOT)
# system python3 inside the namespaces needs the venv's site-packages; the
# exact pythonX.Y directory depends on how the venv was created
for _site in glob.glob(os.path.join(ROOT, ".venv", "lib", "python*", "site-packages")):
    sys.path.insert(0, _site)

from scapy.all import ARP, Ether, IP, TCP, conf, send, sendp

conf.verb = 0


def cmd_pacer(a):
    """Envía SYN a tasas fijas con dport único por paquete (fuerza packet-in) y
    imprime {tp_dst, ts_mono} por paquete para correlacionar con el controlador."""
    iface = a.iface
    t0 = time.monotonic()
    n = 0
    dport = a.dport_base
    intervalo = 1.0 / a.tasa
    fin = t0 + a.ventana
    filas = []
    while time.monotonic() < fin:
        pkt = (Ether(src=a.src_mac, dst=a.dst_mac) / IP(src=a.src_ip, dst=a.dst_ip) /
               TCP(sport=50000 + (n % 15000), dport=dport, flags="S"))
        sendp(pkt, iface=iface, verbose=0)
        ts = time.monotonic()
        filas.append({"tp_dst": dport, "ts_mono": ts})
        dport += 1
        if dport > 65500:
            dport = a.dport_base
        n += 1
        objetivo = t0 + n * intervalo
        restante = objetivo - time.monotonic()
        if restante > 0:
            time.sleep(restante)
    for f in filas:
        print(json.dumps(f), flush=True)
    print(json.dumps({"fin": True, "enviados": n, "ventana_real_s": round(time.monotonic() - t0, 3)}), flush=True)


def cmd_arp_spoof(a):
    """ARP con identidad suplantada (fuera del inventario). Debe ser descartado."""
    pkt = (Ether(src=a.smac, dst="ff:ff:ff:ff:ff:ff") /
           ARP(op=1, hwsrc=a.smac, psrc=a.spa, hwdst="00:00:00:00:00:00", pdst=a.tpa))
    sendp(pkt, iface=a.iface, verbose=0)
    print(json.dumps({"enviado": True, "spa": a.spa, "smac": a.smac, "tpa": a.tpa}), flush=True)


def cmd_mqtt_pub(a):
    import paho.mqtt.client as mqtt
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"pub-{os.getpid()}",
                    protocol=mqtt.MQTTv311)
    if a.tls:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        c.tls_set_context(ctx)
    c.connect(a.ip, 8883 if a.tls else 1883, keepalive=30)
    c.loop_start()
    n, t0 = 0, time.monotonic()
    intervalo = 1.0 / a.mps
    while time.monotonic() - t0 < a.duracion:
        ts_pub = time.monotonic()
        c.publish(a.tema, json.dumps({"seq": n, "ts_pub_mono": ts_pub}), qos=a.qos)
        n += 1
        objetivo = t0 + n * intervalo
        time.sleep(max(0, objetivo - time.monotonic()))
    c.disconnect()
    print(json.dumps({"fin": True, "publicados": n}), flush=True)


def cmd_mqtt_sub(a):
    import paho.mqtt.client as mqtt
    latencias = []
    listo = time.monotonic() + a.duracion + 3

    def on_message(client, userdata, msg):
        try:
            p = json.loads(msg.payload)
            lat = (time.monotonic() - p["ts_pub_mono"]) * 1000
            latencias.append({"tema": msg.topic, "lat_ms": round(lat, 3)})
        except Exception:
            pass

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sub-{os.getpid()}",
                    protocol=mqtt.MQTTv311)
    if a.tls:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        c.tls_set_context(ctx)
    c.on_message = on_message
    c.connect(a.ip, 8883 if a.tls else 1883, keepalive=30)
    c.subscribe(a.tema)
    c.loop_start()
    while time.monotonic() < listo and len(latencias) < a.max_mensajes:
        time.sleep(0.05)
    c.disconnect()
    for f in latencias:
        print(json.dumps(f), flush=True)
    print(json.dumps({"fin": True, "recibidos": len(latencias)}), flush=True)


def cmd_pings(a):
    lat = []
    for _ in range(a.n):
        t0 = time.monotonic()
        r = os.system(f"ping -c1 -W1 {a.dst} >/dev/null 2>&1")
        dt = (time.monotonic() - t0) * 1000
        if r == 0:
            lat.append({"lat_ms": round(dt, 3)})
        time.sleep(a.intervalo)
    for f in lat:
        print(json.dumps(f), flush=True)
    print(json.dumps({"fin": True, "ok": len(lat), "total": a.n}), flush=True)


def cmd_sniff(a):
    from scapy.all import PcapWriter, sniff
    w = PcapWriter(a.salida, linktype=1)
    t0 = time.monotonic()

    def guarda(pkt):
        w.write(pkt)
        return time.monotonic() - t0 >= a.duracion

    sniff(iface=a.iface, prn=guarda, stop_filter=guarda, store=False)
    w.close()
    print(json.dumps({"fin": True, "salida": a.salida}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("pacer")
    p.add_argument("--iface", required=True); p.add_argument("--src-ip", required=True)
    p.add_argument("--src-mac", required=True); p.add_argument("--dst-ip", required=True)
    p.add_argument("--dst-mac", required=True)
    p.add_argument("--tasa", type=float, required=True)
    p.add_argument("--ventana", type=float, required=True)
    p.add_argument("--dport-base", type=int, default=10000)

    p = sub.add_parser("arp-spoof")
    p.add_argument("--iface", required=True); p.add_argument("--spa", required=True)
    p.add_argument("--smac", required=True); p.add_argument("--tpa", required=True)

    p = sub.add_parser("mqtt-pub")
    p.add_argument("--ip", default="10.20.0.200"); p.add_argument("--tema", required=True)
    p.add_argument("--mps", type=float, default=10); p.add_argument("--duracion", type=float, default=10)
    p.add_argument("--qos", type=int, default=0); p.add_argument("--tls", action="store_true")

    p = sub.add_parser("mqtt-sub")
    p.add_argument("--ip", default="10.20.0.200"); p.add_argument("--tema", required=True)
    p.add_argument("--duracion", type=float, default=12); p.add_argument("--tls", action="store_true")
    p.add_argument("--max-mensajes", type=int, default=100000)

    p = sub.add_parser("pings")
    p.add_argument("--dst", required=True); p.add_argument("--n", type=int, default=50)
    p.add_argument("--intervalo", type=float, default=0.05)

    p = sub.add_parser("sniff")
    p.add_argument("--iface", required=True); p.add_argument("--duracion", type=float, default=10)
    p.add_argument("--salida", required=True)

    args = ap.parse_args()
    {"pacer": cmd_pacer, "arp-spoof": cmd_arp_spoof, "mqtt-pub": cmd_mqtt_pub,
     "mqtt-sub": cmd_mqtt_sub, "pings": cmd_pings, "sniff": cmd_sniff}[args.cmd](args)


if __name__ == "__main__":
    main()
