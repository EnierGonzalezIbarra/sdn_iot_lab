# Informe T02: Latencia packet-in → flow-mod y tasa de errores del controlador

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A4']
- **Run**: T02-28542
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `arp_suplantado_descartado` @ arp_spoof: **1.0** [1.0, 1.0] bool (n=10)
- `latencia_p50` @ tasa=10: **0.4415** [0.3975, 0.472] ms (n=10)
- `latencia_p95` @ tasa=10: **0.93** [0.537, 1.0925] ms (n=10)
- `latencia_p99` @ tasa=10: **1.806** [1.1385, 2.4135] ms (n=10)
- `tasa_errores` @ tasa=10: **0.0** [0.0, 0.0] % (n=10)
- `latencia_p50` @ tasa=100: **0.4585** [0.4095, 0.5045] ms (n=10)
- `latencia_p95` @ tasa=100: **1.1005** [0.649, 1.351] ms (n=10)
- `latencia_p99` @ tasa=100: **1.8455** [1.043, 2.29] ms (n=10)
- `tasa_errores` @ tasa=100: **0.0** [0.0, 0.0] % (n=10)
- `latencia_p50` @ tasa=500: **0.4585** [0.419, 0.483] ms (n=10)
- `latencia_p95` @ tasa=500: **0.8575** [0.7115, 1.038] ms (n=10)
- `latencia_p99` @ tasa=500: **1.578** [1.467, 1.8355] ms (n=10)
- `tasa_errores` @ tasa=500: **0.0** [0.0, 0.0] % (n=10)

## Criterios de aceptación del plan

- [INFO] latencia_p95: mediana de las 10 repeticiones ≤ 50 ms en cada condición (propuesto) → no evaluado automáticamente
- [INFO] tasa_errores: 0 en las 10 repeticiones de cada condición → no evaluado automáticamente
- [PASS] arp_suplantado_descartado: 10/10

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
