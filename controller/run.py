"""Arranque del controlador: os-ken 5.0 importa el módulo y busca la clase OSKenApp."""
import sys

sys.path.insert(0, "/app")

from os_ken.base.app_manager import AppManager

AppManager.run_apps(["controller"])
