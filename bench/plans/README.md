# Planes pre-registrados (`bench/plans/`)

Un archivo por prueba del catálogo (T00 a T15). VER los redacta en W0.5, **antes de implementar** los componentes que miden, y se congelan con hash en la compuerta G0.

## Ciclo de vida de un plan

1. `estado: propuesto` — redactado por VER; los niveles y umbrales son propuestas.
2. Ajustes permitidos hasta G0 (se edita el archivo; la versión sube).
3. `congelado` en G0: se registra fecha y hash del archivo; a partir de ahí el plan es inmutable.
4. `script_hash` lo fija VER al escribir el script en `bench/tests/` o `bench/k6/`; `make check-prereg` compara el hash del script y exige que el commit del plan sea anterior al primer CSV del directorio `evidence/`.
5. Cualquier cambio posterior va en `CHANGES/<n>.md` con su motivo y se declara en el artículo. Los ajustes de umbrales que apruebe una compuerta (por ejemplo G1) pasan por ahí.

## Esquema común de los archivos

| Campo | Contenido |
| --- | --- |
| `hipotesis` | lo que la prueba pone a examen, formulado antes de medir |
| `variables.independientes` | condiciones y sus niveles |
| `variables.controladas` | lo que se mantiene fijo y cómo |
| `metricas` | nombre, unidad y definición exacta de cada métrica (una fila por métrica en `results.csv`) |
| `protocolo` | estado inicial (`make reset-lab`), warmup (`warmup=1`, conservado), ventana por condición, 10 repeticiones |
| `criterio_aceptacion` | contra qué se declara pasada o fallida |
| `analisis_estadistico` | descriptivo fijo + comparaciones no paramétricas con corrección de Holm y tamaño del efecto; declaración de potencia con n=10 |
| `salida_csv` | columna `condicion` y lista de `metricas_fila` para `results.csv` |

## Convenciones fijas de todas las pruebas

- **10 repeticiones por condición**; cada repetición parte de `make reset-lab` y corre sola bajo `make lease`.
- **Orden aleatorizado** de condiciones dentro de cada repetición con la semilla de la repetición (maestra **20261120**), registrada en la columna `semilla` del CSV.
- **Fallos conservados**: fila con `estado=fallo`, se repite aparte; se exigen 10 válidas por condición. Ningún valor atípico se elimina.
- **Solo componentes reales**: `PUBLISH=1` marca `real=true` y rechaza simuladores (`FakeController` y similares).
- **Descriptivo fijo**: mediana, IQR, media, desviación e IC95 por bootstrap de 10 000 remuestreos (semilla 20261120). `summary.csv` lo genera script, nunca a mano.
- **Potencia declarada**: con n=10 y α=0,05 (pareada), la potencia ≈0,8 exige un efecto grande (desplazamiento de mediana ≈1 σ del par); diferencias menores se declaran no concluyentes con su IC.
- **Duración por repetición**: la declara cada plan; las pruebas de estabilidad (C1 en T12, B7 en T11) usan repeticiones de 1 h y se planifican en ventanas nocturnas.
