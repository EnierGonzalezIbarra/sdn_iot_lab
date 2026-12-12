#!/usr/bin/env python3
"""Guarda del ejecutor de ataques (tarea C2). Todo ataque pasa por aquí:
valida el objetivo contra el inventario y limita la tasa. VER y REV-SEG la
prueban con objetivos fuera de rango."""
import ipaddress
import json

RANGO_LAB = ipaddress.ip_network("10.20.0.0/24")
TASA_MAX_PPS = 5000


class ObjetivoFueraDeRango(Exception):
    pass


def validar_objetivo(ip: str) -> str:
    """Aborta si el objetivo no está dentro del rango del laboratorio."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        raise ObjetivoFueraDeRango(f"IP no válida: {ip}")
    if addr not in RANGO_LAB:
        raise ObjetivoFueraDeRango(
            f"objetivo {ip} fuera del rango {RANGO_LAB}: abortando")
    return ip


def validar_tasa(paquetes_por_segundo: int) -> int:
    """Limita la tasa al máximo del laboratorio."""
    if paquetes_por_segundo > TASA_MAX_PPS:
        return TASA_MAX_PPS
    return max(1, int(paquetes_por_segundo))


def fila_ground_truth(ataque: str, variante: str, objetivo: str, inicio: float,
                      fin: float, detalle: dict) -> dict:
    """Fila de ground truth que toda ejecución debe dejar (verificación de C2)."""
    return {"ts_inicio": inicio, "ts_fin": fin, "ataque": ataque,
            "variante": variante, "objetivo_ip": objetivo, **detalle}


def guardar_gt(fila: dict, ruta: str):
    import os
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "a") as f:
        f.write(json.dumps(fila) + "\n")
