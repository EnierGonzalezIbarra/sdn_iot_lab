# Compuertas de fuente (`verify/`)

Cada `verify/<id>.sh` es una **compuerta de fuente**: comprobaciones baratas y
deterministas sobre el código del repositorio. No ejecuta hardware, no levanta
el laboratorio, no lanza benchmarks y no produce evidencia.

## Qué comprueba

- Que existen los ficheros y directorios que son el entregable real de la
  implementación v0 (las rutas del plan que aún no existen se documentan como
  *pendiente* en `wp/<id>.yml` y, si otro agente las está creando —`eval/`,
  `paper/`—, se omiten sin fallar).
- Que los ficheros Python parsean (`ast.parse`, con `PYTHONDONTWRITEBYTECODE=1`).
- Que el YAML y el JSON parsean cuando `python3` tiene `pyyaml`; si no está
  disponible, se omite el parseo YAML con una nota.
- Aserciones puras sobre la lógica ya implementada: `attacks/run.py`
  (guarda de rango y tasa), `sensor/policy.py` (M0 y objetivo fuera de rango),
  `sensor/correlate.py` (disparo, ventana y sentido), `data/dataset.py`
  (etiquetas), `ml/inference.py` (forma del módulo). Los módulos que otros
  agentes están creando (`eval/metrics.py`, `paper/check_numbers.py`) solo se
  comprueban si ya están presentes.
- Que las líneas `[HOST-ONLY]` y el aviso final están presentes (W0.4).

Salida: `verify <id>: fuente OK; verificacion en host PENDIENTE`. Las líneas
`[HOST-ONLY]` son **comandos que deben ejecutarse en el host privilegiado**;
no se ejecutan aquí.

## Uso

```bash
make verify WP=A8          # equivalente: bash verify/A8.sh
for f in verify/*.sh; do bash "$f" >/dev/null || echo "FAIL $f"; done
```

## Qué NO significa una compuerta verde

**Una compuerta verde NO es una tarea verificada ni evidencia completa.**
Solo dice que la fuente requerida existe y es coherente. La verificación en
host (OVS, namespaces, Suricata, controlador, corridas con 10 repeticiones)
queda registrada en `reports/pending-external-machine.md`. Las compuertas
humanas G0–G5 están **asumidas, no ejecutadas**: aquí no se registra ninguna
aprobación real ni se fabrica evidencia en `evidence/`.

Las tarjetas `wp/<id>.yml` siguen la plantilla de `plan.md`. Cuando una ruta
del plan no existe en el árbol v0, la tarjeta lista la ruta real como
entregable actual y marca la del plan como `pendiente`.
