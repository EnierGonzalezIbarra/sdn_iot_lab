# `sensor/src/`: rutas planeadas frente a código v0

El plan describe siete módulos aquí; el laboratorio v0 ya los implementa en la
raíz del repositorio. Cada archivo de este directorio es un shim que re-exporta
la implementación real, así que solo hay una copia de la lógica.

| Ruta planeada | Implementación v0 | Símbolos |
| --- | --- | --- |
| `sensor/src/suricata_feed.py` | `sensor/eve_feed.py` | `EveFeed` |
| `sensor/src/correlate.py` | `sensor/correlate.py` | `correlar`, `flush`, `SIDS`, `VENTANA_S` |
| `sensor/src/policy.py` | `sensor/policy.py` | `decidir_y_aplicar`, `guardar_decision` (+ guarda de inventario, ver abajo) |
| `sensor/src/preprocess.py` | `data/features.py` | `extraer`, `a_csv` |
| `sensor/src/inference.py` | `ml/inference.py` | `cargar`, `predecir`, `probabilidades` |
| `sensor/src/metrics.py` | `sensor/sensor.py` | `contador`, `metrics_server` |
| `sensor/src/ofstats_detector.py` | `sensor/ofstats.py` | `OfstatsDetector` |

Uso desde la raíz del repositorio:

```python
from sensor.src.correlate import correlar
from sensor.src.policy import decidir_y_aplicar
```

**Desviaciones declaradas**

- No existe `sensor/src/capture.py` (B2): `data/features.py` ya extrae flujos
  de un PCAP y es la única implementación del extractor v0.
- `preprocess.py` e `inference.py` importan scapy/numpy de forma diferida para
  que el resto del paquete funcione sin esas dependencias; el acceso a sus
  funciones sí las requiere, igual que los módulos originales.
- El shim de `policy.py` añade una guarda de inventario: una IP ausente de
  `contracts/devices.json` produce `{"accion": "ninguna"}` sin llamar al
  controlador. La política v0 solo comprobaba el prefijo `10.20.`; la guarda
  completa por MAC vive en `controller/controller.py`. Esto es lo que permite
  verificar la propiedad A11 sin levantar el laboratorio.
