# Observabilidad v0 (tarea A13)

## Métricas del sensor

`sensor/sensor.py` sirve sus contadores en `http://127.0.0.1:9100/metrics`
(texto plano, una línea `nombre valor` por métrica). Nombres exactos (el
`contador` del sensor):

| métrica | significado |
| --- | --- |
| `alertas` | eventos de alerta leídos de `eve.json` |
| `eventos` | eventos de ataque emitidos por la correlación |
| `decisiones` | decisiones de política M0-M3 aplicadas/registradas |
| `errores` | líneas EVE malformadas y otros fallos de proceso |
| `fp` | falsos positivos potenciales (decisiones sobre hosts sin ataque activo) |

## Tablero de Grafana

`dashboard.json` tiene un panel por métrica (5 paneles de tipo `timeseries`,
expresiones PromQL con el nombre exacto de la métrica) y una variable de
datasource `${DS_SANDBOX}` para apuntar al origen que se use. Importarlo en
Grafana tal cual.

La v0 **no incluye Prometheus**: el tablero es la plantilla acordada en A13 y
se valida con el exportador falso; con el sensor real, un Prometheus que
haga scrape del endpoint `:9100/metrics` (líneas sin HELP/TYPE son válidas en
el formato de exposición) alimenta los mismos paneles.

## Exportador falso

`fake_exporter.py` sirve las mismas métricas desde un archivo JSON con
http.server de la biblioteca estándar (sin dependencias):

```bash
echo '{"alertas": 12, "eventos": 3, "decisiones": 1, "errores": 0, "fp": 0}' \
  > infra/observability/metrics.json
.venv/bin/python infra/observability/fake_exporter.py --puerto 9101
curl -s http://127.0.0.1:9101/metrics   # mismas líneas que el sensor real
```

- `--datos metrics.json` (por defecto `metrics.json` junto al script; si falta
  o está malformado sirve todo a 0 — el exportador es falso, nunca inventa
  cifras).
- `--puerto 9101` por defecto para no chocar con el sensor real (`:9100`).
- Lee el JSON en cada petición: editar el archivo basta para ver cambios.

Criterio A13: con el exportador falso **todos los paneles muestran datos**;
con el sensor real, ninguno queda vacío durante una corrida con ataques.
Ambas comprobaciones se hacen en el host ([HOST-ONLY]); aquí solo existe la
fuente.
