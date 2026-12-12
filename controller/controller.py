"""Controlador OF1.3 v0 sobre os-ken: reenvío con microsegmentación por
inventario, API REST de mitigación (cuarentena, tasa, redirección, bloqueo,
restablecer), estadísticas de puertos y registro de eventos para las pruebas.
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from os_ken.base import app_manager
from os_ken.controller import ofp_event
from os_ken.controller.handler import CONFIG_DISPATCHER, DEAD_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from os_ken.lib.packet import arp, ethernet, ipv4, packet, tcp, udp
from os_ken.ofproto import ofproto_v1_3
from os_ken.ofproto import ofproto_v1_3_parser as parser

SRV_IP = "10.20.0.200"
RUNS = "/app/runs"
COOKIES = {"fwd": 0x100, "cuarentena": 0x200, "cuarentena_inv": 0x201,
           "tasa": 0x300, "redireccion": 0x400, "bloqueo": 0x500, "microseg": 0x600}
MASCARA_MITIGACION = 0xFFFFFF00
SYNC_BARRIER = threading.Event()
SYNC_STATS = threading.Event()


def log_event(tipo: str, **kw):
    rec = {"ts_mono": time.monotonic(), "ts_utc": time.time(), "tipo": tipo, **kw}
    os.makedirs(os.path.join(RUNS, "lab", "controller"), exist_ok=True)
    with open(os.path.join(RUNS, "lab", "controller", "events.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


class SdnController(app_manager.OSKenApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mac_port: dict[str, int] = {}
        self.dp = None
        self.connected = False
        self.srv_mac = None
        self.hp_mac = None
        self.inventario: set[str] = set()
        self._cargar_inventario()
        self.stats: dict = {}
        self._rest()

    def _cargar_inventario(self):
        try:
            with open("/app/contracts/devices.json") as f:
                inv = json.load(f)
            self.inventario = {d["mac"] for d in inv["dispositivos"]}
            self.srv_mac = inv["infra"]["srv"]["mac"]
            self.hp_mac = inv["infra"]["honeypot"]["mac"]
            self.inventario.update({self.srv_mac, self.hp_mac,
                                    inv["infra"]["atacante"]["mac"]})
        except Exception as e:
            log_event("inventario_faltante", detalle=str(e))

    # ---------- ciclo OpenFlow ----------
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features(self, ev):
        dp = ev.msg.datapath
        self.dp = dp
        ofp = dp.ofproto
        self.connected = True
        # tabla-miss: todo lo no emparejado sube al controlador
        miss = parser.OFPFlowMod(datapath=dp, priority=0,
                                 match=parser.OFPMatch(),
                                 instructions=[parser.OFPInstructionActions(
                                     ofp.OFPIT_APPLY_ACTIONS,
                                     [parser.OFPActionOutput(ofp.OFPP_CONTROLLER,
                                                             ofp.OFPCML_MAX)])])
        dp.send_msg(miss)
        log_event("conectado", datapath=f"{dp.id:016x}")

    @set_ev_cls(ofp_event.EventOFPStateChange, DEAD_DISPATCHER)
    def desconectado(self, ev):
        self.connected = False
        self.dp = None
        log_event("of_desconectado")

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in(self, ev):
        msg = ev.msg
        dp = msg.datapath
        ofp = dp.ofproto
        if not msg.data:
            return
        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        if eth is None:
            return
        in_port = msg.match.get("in_port", 0)
        self.mac_port[eth.src] = in_port

        arp_h = pkt.get_protocol(arp.arp)
        if arp_h is not None:
            self._arp(arp_h, eth, in_port, msg)
            return
        ip_h = pkt.get_protocol(ipv4.ipv4)
        if ip_h is None:
            self._enviar(dp, msg, [parser.OFPActionOutput(ofp.OFPP_NORMAL)])
            return

        # política de inventario: primero el origen, luego el destino
        if eth.src not in self.inventario:
            log_event("drop", motivo="src_fuera_inventario", src_mac=eth.src)
            return
        if eth.dst != self.srv_mac:
            if eth.src != self.srv_mac:
                # microsegmentación: device→device bloqueado (todo protocolo)
                l4b = pkt.get_protocol(tcp.tcp) or pkt.get_protocol(udp.udp)
                match_kw = {}
                if l4b is not None:
                    match_kw = {"ip_proto": ip_h.proto,
                                "tcp_dst" if isinstance(l4b, tcp.tcp) else "udp_dst": l4b.dst_port}
                self._flow(dp, parser.OFPMatch(in_port=in_port, eth_src=eth.src,
                                               eth_dst=eth.dst, eth_type=0x0800, **match_kw),
                           priority=200, cookie=COOKIES["microseg"], idle_timeout=30, actions=[])
                log_event("drop", motivo="microseg_dst_no_permitido",
                          src_mac=eth.src, dst_mac=eth.dst)
                return
            # tráfico de retorno del broker hacia el dispositivo: permitido
            puerto = self.mac_port.get(eth.dst, ofp.OFPP_NORMAL)
            self._flow(dp, parser.OFPMatch(in_port=in_port, eth_src=eth.src,
                                           eth_dst=eth.dst, eth_type=0x0800,
                                           ip_proto=ip_h.proto, ipv4_src=ip_h.src),
                       priority=100, cookie=COOKIES["fwd"], idle_timeout=30,
                       actions=[parser.OFPActionOutput(puerto)])
            self._enviar(dp, msg, [parser.OFPActionOutput(puerto)])
            return

        l4 = pkt.get_protocol(tcp.tcp) or pkt.get_protocol(udp.udp)
        t_packet_in = time.monotonic()
        puerto = self.mac_port.get(eth.dst, ofp.OFPP_NORMAL)
        if l4 is not None:
            l4_key = "tcp_dst" if isinstance(l4, tcp.tcp) else "udp_dst"
            match = parser.OFPMatch(in_port=in_port, eth_src=eth.src, eth_dst=eth.dst,
                                    eth_type=0x0800, ip_proto=ip_h.proto,
                                    ipv4_dst=ip_h.dst, **{l4_key: l4.dst_port})
            detalle = {"tp_dst": l4.dst_port, "ipv4_dst": ip_h.dst}
        else:
            match = parser.OFPMatch(in_port=in_port, eth_src=eth.src, eth_dst=eth.dst,
                                    eth_type=0x0800, ipv4_dst=ip_h.dst)
            detalle = {"ipv4_dst": ip_h.dst}
        self._flow(dp, match, priority=100, cookie=COOKIES["fwd"], idle_timeout=30,
                   actions=[parser.OFPActionOutput(puerto)])
        log_event("fwd", lat_ms=round((time.monotonic() - t_packet_in) * 1000, 3),
                  tp_dst=l4.dst_port if l4 is not None else 0, cookie=COOKIES["fwd"])
        self._enviar(dp, msg, [parser.OFPActionOutput(puerto)])

    def _arp(self, arp_h, eth, in_port, msg):
        dp = msg.datapath
        if arp_h.opcode == arp.ARP_REQUEST and arp_h.src_mac not in self.inventario \
                and arp_h.src_ip != "0.0.0.0":
            log_event("arp_spoof", src_mac=arp_h.src_mac, spa=arp_h.src_ip,
                      tpa=arp_h.dst_ip, in_port=in_port)
            return  # descartado: no sale del conmutador
        # la MAC del broker es estática (inventario); el puerto se aprende en packet_in
        self._enviar(dp, msg, [parser.OFPActionOutput(dp.ofproto.OFPP_NORMAL)])

    def _enviar(self, dp, msg, acciones):
        datos = None if msg.buffer_id != ofproto_v1_3.OFP_NO_BUFFER else msg.data
        out = parser.OFPPacketOut(datapath=dp, buffer_id=msg.buffer_id,
                                  in_port=msg.match.get("in_port", 0),
                                  actions=acciones, data=datos)
        dp.send_msg(out)

    def _flow(self, dp, match, *, priority=100, cookie=0, idle_timeout=0,
              hard_timeout=0, actions=None, instructions=None, command=None,
              cookie_mask=0):
        ofp = dp.ofproto
        if instructions is None:
            instructions = [parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS, actions or [])]
        fm = parser.OFPFlowMod(datapath=dp, priority=priority, cookie=cookie,
                               cookie_mask=cookie_mask, idle_timeout=idle_timeout,
                               hard_timeout=hard_timeout, match=match,
                               instructions=instructions,
                               command=command if command is not None else ofp.OFPFC_ADD)
        dp.send_msg(fm)

    @set_ev_cls(ofp_event.EventOFPErrorMsg, MAIN_DISPATCHER)
    def of_error(self, ev):
        log_event("of_error", of_tipo=ev.msg.type, of_codigo=ev.msg.code)

    @set_ev_cls(ofp_event.EventOFPPortStatsReply, MAIN_DISPATCHER)
    def port_stats(self, ev):
        self.stats = {str(s.port_no): {"rx_packets": s.rx_packets, "tx_packets": s.tx_packets,
                                       "rx_bytes": s.rx_bytes, "tx_bytes": s.tx_bytes,
                                       "rx_dropped": s.rx_dropped, "tx_dropped": s.tx_dropped}
                      for s in ev.msg.body}
        SYNC_STATS.set()

    @set_ev_cls(ofp_event.EventOFPBarrierReply, MAIN_DISPATCHER)
    def barrier_reply(self, ev):
        SYNC_BARRIER.set()

    # ---------- mitigación (invocada desde el hilo REST) ----------
    def mitigar(self, req: dict) -> dict:
        accion = req.get("accion", "")
        obj = req.get("objetivo_ip", "")
        timeout = int(req.get("timeout_s", 0))
        if not obj.startswith("10.20."):
            return {"ok": False, "error": "objetivo fuera del rango del laboratorio"}
        if not self.dp:
            return {"ok": False, "error": "controlador sin conexión OpenFlow"}
        dp, ofp = self.dp, self.dp.ofproto
        t0 = time.monotonic()
        if accion in ("cuarentena", "bloqueo"):
            cookie = COOKIES["cuarentena"] if accion == "cuarentena" else COOKIES["bloqueo"]
            hard = timeout if accion == "cuarentena" else 0
            self._flow(dp, parser.OFPMatch(eth_type=0x0800, ipv4_src=obj), priority=300, cookie=cookie,
                       hard_timeout=hard, actions=[])
            self._flow(dp, parser.OFPMatch(eth_type=0x0800, ipv4_dst=obj), priority=300,
                       cookie=COOKIES["cuarentena_inv"], hard_timeout=hard, actions=[])
        elif accion == "tasa":
            meter_id = int(obj.rsplit(".", 1)[1])
            rate = int(req.get("paquetes_por_segundo", 10))
            meter = parser.OFPMeterMod(datapath=dp, command=ofp.OFPMC_ADD,
                                       flags=ofp.OFPMF_PKTPS, meter_id=meter_id,
                                       bands=[parser.OFPMeterBandDrop(rate=rate, burst_size=0)])
            dp.send_msg(meter)
            self._flow(dp, parser.OFPMatch(eth_type=0x0800, ipv4_src=obj), priority=250,
                       cookie=COOKIES["tasa"], hard_timeout=timeout,
                       instructions=[parser.OFPInstructionMeter(meter_id=meter_id),
                                     parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS,
                                                                  [parser.OFPActionOutput(ofp.OFPP_NORMAL)])])
        elif accion == "redireccion":
            hp_mac = req.get("honeypot_mac", self.hp_mac or "02:00:00:00:00:c9")
            self._flow(dp, parser.OFPMatch(eth_type=0x0800, ipv4_src=obj), priority=250,
                       cookie=COOKIES["redireccion"], hard_timeout=timeout,
                       instructions=[parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS,
                                                                  [parser.OFPActionSetField(eth_dst=hp_mac),
                                                                   parser.OFPActionOutput(ofp.OFPP_NORMAL)])])
        elif accion == "restablecer":
            self._flow(dp, parser.OFPMatch(eth_type=0x0800, ipv4_src=obj), command=ofp.OFPFC_DELETE,
                       cookie=0, cookie_mask=MASCARA_MITIGACION)
            self._flow(dp, parser.OFPMatch(eth_type=0x0800, ipv4_dst=obj), command=ofp.OFPFC_DELETE,
                       cookie=0, cookie_mask=MASCARA_MITIGACION)
            meter = parser.OFPMeterMod(datapath=dp, command=ofp.OFPMC_DELETE,
                                       meter_id=int(obj.rsplit(".", 1)[1]))
            dp.send_msg(meter)
        else:
            return {"ok": False, "error": f"accion desconocida: {accion}"}
        SYNC_BARRIER.clear()
        dp.send_msg(parser.OFPBarrierRequest(datapath=dp))
        if not SYNC_BARRIER.wait(timeout=10):
            return {"ok": False, "error": "barrier sin respuesta"}
        log_event("mitigacion", accion=accion, objetivo=obj, timeout_s=timeout,
                  latencia_ms=round((time.monotonic() - t0) * 1000, 3))
        return {"ok": True, "accion": accion, "objetivo": obj, "timeout_s": timeout}

    def stats_ports(self) -> dict:
        if not self.dp:
            return {"error": "sin conexión"}
        SYNC_STATS.clear()
        self.dp.send_msg(parser.OFPPortStatsRequest(datapath=self.dp, flags=0, port=0))
        if not SYNC_STATS.wait(timeout=6):
            return {"error": "stats sin respuesta"}
        return self.stats

    # ---------- API REST ----------
    def _rest(self):
        ctl = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _json(self, obj, code=200):
                payload = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self):
                if self.path == "/health":
                    return self._json({"of_conectado": ctl.connected, "ts": time.time()})
                if self.path == "/stats/ports":
                    return self._json(ctl.stats_ports())
                self._json({"error": "ruta desconocida"}, 404)

            def do_POST(self):
                if self.path != "/mitigar":
                    return self._json({"error": "ruta desconocida"}, 404)
                try:
                    req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                    return self._json(ctl.mitigar(req))
                except Exception as e:
                    return self._json({"ok": False, "error": str(e)}, 400)

        servidor = ThreadingHTTPServer(("0.0.0.0", 8081), Handler)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
