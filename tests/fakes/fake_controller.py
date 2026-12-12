"""FakeController: simulador v0 (tarea W0.3) del contrato REST del controlador
en `contracts/openapi-controller.yaml` — /mitigar, /stats/ports y /stats/flows —
implementado en proceso, sin OpenFlow ni sockets. Misma semántica que
controller/controller.py (guarda de rango 10.20., cookies de mitigación,
meter_id derivado del último octeto, hard_timeout por acción).

Solo sirve para desarrollo y pruebas de contrato: el arnés marca real=false
las corridas que lo usen y con PUBLISH=1 las rechaza (bench/lib/harness.py).
"""
import copy
import time

COOKIES = {"cuarentena": 0x200, "cuarentena_inv": 0x201, "tasa": 0x300,
           "redireccion": 0x400, "bloqueo": 0x500}
ACCIONES = ("cuarentena", "bloqueo", "tasa", "redireccion", "restablecer")
RANGO = "10.20."


class FakeController:
    """Estado de mitigación y contadores sintéticos; reloj inyectable para
    probar la caducidad de las reglas sin esperar en tiempo real."""

    def __init__(self, reloj=time.time):
        self.reloj = reloj
        self.flujos: list[dict] = []   # entradas FlowEntry + "expira_ts" (None = permanente)
        self.meters: dict[int, int] = {}  # meter_id -> pps
        self.contadores = {
            "1": {"rx_packets": 1200, "tx_packets": 900, "rx_bytes": 96000,
                  "tx_bytes": 72000, "rx_dropped": 0, "tx_dropped": 0},
            "2": {"rx_packets": 3500, "tx_packets": 3000, "rx_bytes": 280000,
                  "tx_bytes": 240000, "rx_dropped": 1, "tx_dropped": 0},
        }

    # ---------- POST /mitigar ----------
    def mitigar(self, req: dict) -> dict:
        accion = req.get("accion", "")
        obj = req.get("objetivo_ip", "")
        if accion not in ACCIONES:
            return {"ok": False, "error": f"accion desconocida: {accion}"}
        if not isinstance(obj, str) or not obj.startswith(RANGO):
            return {"ok": False, "error": "objetivo fuera del rango del laboratorio"}
        timeout = int(req.get("timeout_s", 0) or 0)
        if timeout < 0:
            return {"ok": False, "error": "timeout_s negativo"}
        if accion in ("cuarentena", "bloqueo"):
            cookie = COOKIES["cuarentena"] if accion == "cuarentena" else COOKIES["bloqueo"]
            duro = timeout if accion == "cuarentena" else 0  # bloqueo: sin caducidad automática
            self._add_flujo(0x0800, "ipv4_src", obj, 300, cookie, [], duro)
            self._add_flujo(0x0800, "ipv4_dst", obj, 300, COOKIES["cuarentena_inv"], [], duro)
        elif accion == "tasa":
            meter_id = int(obj.rsplit(".", 1)[1])
            pps = int(req.get("paquetes_por_segundo", 10))
            if not 1 <= pps <= 5000:
                return {"ok": False, "error": "paquetes_por_segundo fuera de 1..5000"}
            self.meters[meter_id] = pps
            self._add_flujo(0x0800, "ipv4_src", obj, 250, COOKIES["tasa"],
                            [f"meter:{meter_id}", "output:NORMAL"], timeout)
        elif accion == "redireccion":
            hp_mac = req.get("honeypot_mac", "02:00:00:00:00:c9")
            self._add_flujo(0x0800, "ipv4_src", obj, 250, COOKIES["redireccion"],
                            [f"set_field:eth_dst->{hp_mac}", "output:NORMAL"], timeout)
        elif accion == "restablecer":
            # como el controlador real: borra las reglas de mitigación del objetivo
            self.flujos = [f for f in self.flujos if f.get("objetivo") != obj]
            self.meters.pop(int(obj.rsplit(".", 1)[1]), None)
        return {"ok": True, "accion": accion, "objetivo": obj, "timeout_s": timeout}

    def _add_flujo(self, eth_type, campo, valor, prioridad, cookie, acciones, duro_s):
        self.flujos.append({
            "cookie": f"0x{cookie:x}", "tabla": 0, "prioridad": prioridad,
            "partido": {"eth_type": eth_type, campo: valor, "objetivo": valor},
            "acciones": acciones, "objetivo": valor,
            "duro_s": duro_s,
            "expira_ts": (self.reloj() + duro_s) if duro_s > 0 else None,
        })

    # ---------- GET /stats/ports ----------
    def stats_ports(self) -> dict:
        return copy.deepcopy(self.contadores)

    # ---------- GET /stats/flows ----------
    def stats_flows(self) -> list[dict]:
        ahora = self.reloj()
        salida = []
        for f in self.flujos:
            if f["expira_ts"] is not None and ahora >= f["expira_ts"]:
                continue  # la regla caducó (hard_timeout cumplido)
            entrada = {k: v for k, v in f.items() if k not in ("expira_ts", "objetivo")}
            salida.append(entrada)
        return salida

    # ---------- uso en pruebas ----------
    def hay_mitigacion(self) -> bool:
        """Eq. de `ovs-ofctl dump-flows`: alguna regla de mitigación viva."""
        return any(f["cookie"] in tuple(f"0x{c:x}" for c in COOKIES.values())
                   for f in self.stats_flows())
