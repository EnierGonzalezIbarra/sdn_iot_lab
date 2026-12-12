#!/usr/bin/env python3
"""C5: etiquetado de flujos dentro de ventanas de ataque.

Las ventanas son filas de `runs/lab/ground_truth.jsonl` (ts_inicio, ts_fin,
ataque, variante, objetivo_ip). La función `etiquetar` es pura: no lee archivos
ni modifica sus entradas; devuelve copias con `etiqueta` y `ataque`.

Un flujo se etiqueta como ataque si su marca de tiempo cae dentro de una
ventana, inclusive en ambos extremos. Si la ventana tiene objetivo_ip y el
flujo tiene dst_ip, ambos deben coincidir: evita etiquetar tráfico benigno que
ocurra en la misma ventana hacia otro destino.
"""
import json


def cargar_ventanas(ruta: str) -> list[dict]:
    """Lee un ground_truth.jsonl; las líneas vacías o mal formadas se ignoran."""
    ventanas = []
    with open(ruta) as f:
        for linea in f:
            if not linea.strip():
                continue
            try:
                v = json.loads(linea)
            except ValueError:
                continue
            if "ts_inicio" in v and "ts_fin" in v:
                ventanas.append(v)
    return ventanas


def etiquetar(flujos: list[dict], ventanas: list[dict]) -> list[dict]:
    """Devuelve copias de los flujos con etiqueta ('ataque' o 'normal')."""
    salida = []
    for flujo in flujos:
        ts = float(flujo["ts"])
        encontrada = None
        for v in ventanas:
            ini, fin = float(v["ts_inicio"]), float(v["ts_fin"])
            if not ini <= ts <= fin:
                continue
            objetivo = v.get("objetivo_ip")
            dst = flujo.get("dst_ip")
            if objetivo and dst and dst != objetivo:
                continue
            encontrada = v
            break  # primera ventana que coincide, orden determinista
        salida.append({**flujo, "etiqueta": "ataque" if encontrada else "normal",
                       "ataque": encontrada.get("ataque") if encontrada else None})
    return salida


if __name__ == "__main__":
    ventanas = [{"ts_inicio": 100.0, "ts_fin": 105.0, "ataque": "escaneo",
                 "objetivo_ip": "10.20.0.12"}]
    flujos = [
        {"id": "a", "ts": 99.999, "dst_ip": "10.20.0.12"},
        {"id": "b", "ts": 100.0, "dst_ip": "10.20.0.12"},
        {"id": "c", "ts": 105.0, "dst_ip": "10.20.0.12"},
        {"id": "d", "ts": 105.001, "dst_ip": "10.20.0.12"},
        {"id": "e", "ts": 102.0, "dst_ip": "10.20.0.99"},
    ]
    r = etiquetar(flujos, ventanas)
    assert [f["etiqueta"] for f in r] == ["normal", "ataque", "ataque", "normal", "normal"]
    assert [f["ataque"] for f in r] == [None, "escaneo", "escaneo", None, None]
    assert flujos[0].get("etiqueta") is None  # la entrada no se mutó
    print(json.dumps(r, sort_keys=True))
    print("label self-test OK")
