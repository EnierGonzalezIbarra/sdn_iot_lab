# Evidencia de demostración (`evidence-demo/`)

Cada directorio `T<nn>/` contiene la ejecución de una prueba del catálogo en
**modo demostración**: las ventanas del plan están reescaladas según
`bench/demo_profile.json` para validar el pipeline completo en minutos.

**Las corridas demo no son publicables.** Las cifras del artículo salen
exclusivamente de `evidence/<prueba>/`, generado con el mismo arnés sin
`--demo` (perfil completo del plan; T11/T12/T13 requieren ventanas nocturnas
de 1-3 h por repetición).

## Contenido de cada directorio

| Archivo | Contenido |
| --- | --- |
| `plan.yml` | enlace al plan pre-registrado (`bench/plans/T<nn>.yml`, congelado en G0) |
| `env.json` | kernel, CPU, gobernador, versiones de herramientas, commit, semilla maestra, hash del script, perfil usado |
| `commands.log` | cada comando ejecutado con su código de salida y duración |
| `raw/<prueba>_repNN.csv` | muestras crudas por repetición y condición |
| `results.csv` | formato largo: `run_id,prueba,tarea,commit,repeticion,condicion,metrica,valor,unidad,warmup,real,estado,semilla,inicio_utc,fin_utc,notas` |
| `summary.csv` | mediana, IQR, media, desviación e IC95 por bootstrap (10 000 remuestreos, semilla 20261120), solo filas `estado=ok` y `warmup=0` |
| `report.md` | métricas frente a los criterios del plan (PASS/FAIL/INFO) y desviaciones declaradas |
| `manifest.sha256` | hash de todos los archivos anteriores |

## Verificación

```bash
.venv/bin/python bench/lib/check_prereg.py     # planes y scripts no alterados tras la corrida
.venv/bin/python bench/lib/check_evidence.py   # esquema de evidencia completo
```
