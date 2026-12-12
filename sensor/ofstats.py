"""Detector sobre contadores OpenFlow (tarea B8, escenario S6): sondea
/stats/ports del controlador y detecta puertos con tasa anómala de paquetes.

Comparación declarada: este detector ve el tráfico desde el plano de control
(contadores del conmutador) mientras el detector del espejo ve los paquetes
reales (Suricata). T11 los evalúa sobre las mismas ventanas de ataque.
"""
import json
import time
import urllib.request


class OfstatsDetector:
    def __init__(self, puertos_dispositivos: dict[str, int], umbral_pps: float = 150.0,
                 ventana: int = 3):
        """puertos_dispositivos: {'10.20.0.11': ofport, ...}; umbral en pps."""
        self.puertos = puertos_dispositivos
        self.umbral = umbral_pps
        self.ventana = ventana
        self.prev: dict[str, tuple[float, int]] = {}
        self.sospechas: dict[str, int] = {}

    def leer(self) -> dict[str, dict] | None:
        try:
            with urllib.request.urlopen("http://127.0.0.1:8081/stats/ports", timeout=6) as r:
                return json.loads(r.read())
        except Exception:
            return None

    def paso(self) -> list[dict]:
        """Un sondeo: devuelve decisiones de sospecha nuevas."""
        stats = self.leer()
        if not stats:
            return []
        ahora = time.monotonic()
        sospechas = []
        for ip, port in self.puertos.items():
            e = stats.get(str(port))
            if not e:
                continue
            total = e["rx_packets"] + e["tx_packets"]
            if ip in self.prev:
                t_prev, tot_prev = self.prev[ip]
                dt = ahora - t_prev
                if dt > 0.5:
                    pps = (total - tot_prev) / dt
                    if pps > self.umbral:
                        self.sospechas[ip] = self.sospechas.get(ip, 0) + 1
                        if self.sospechas[ip] >= self.ventana:
                            del self.sospechas[ip]
                            sospechas.append({"objetivo_ip": ip, "origen": "ofstats",
                                              "pps": round(pps, 1), "ts": time.time()})
                    else:
                        self.sospechas[ip] = max(0, self.sospechas.get(ip, 0) - 1)
            self.prev[ip] = (ahora, total)
        return sospechas
