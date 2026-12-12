"""Sigue un archivo EVE de Suricata desde el final (equivalente a tail -f).
Tolera truncado y rotación. Uso: feed = EveFeed(ruta); for linea in feed.nuevas(): ..."""
import os
import time


class EveFeed:
    def __init__(self, ruta: str):
        self.ruta = ruta
        self._fh = None
        self._ino = None

    def _abrir(self):
        try:
            self._fh = open(self.ruta, "r")
            self._fh.seek(0, os.SEEK_END)  # solo eventos nuevos
            self._ino = os.stat(self.ruta).st_ino
        except FileNotFoundError:
            self._fh = None

    def nuevas(self) -> list[str]:
        if self._fh is None:
            self._abrir()
            if self._fh is None:
                return []
        try:
            if os.stat(self.ruta).st_ino != self._ino:  # rotado
                self._fh.close()
                self._abrir()
                return []
        except FileNotFoundError:
            return []
        return [l for l in self._fh.readlines() if l.strip()]

    def cerrar(self):
        if self._fh:
            self._fh.close()
            self._fh = None
