# Informe T07: API de mitigación: latencia por acción, instalación de regla y caducidad real

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A9']
- **Run**: T07-35354
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `api_p95` @ accion=bloqueo: **3.76** [1.985, 149.53] ms (n=10)
- `t_regla_en_flows` @ accion=bloqueo: **34.565** [29.45, 52.075] ms (n=10)
- `api_p95` @ accion=cuarentena: **3.22** [2.08, 218.1] ms (n=10)
- `desviacion_timeout` @ accion=cuarentena: **0.1525** [0.031, 0.2595] s (n=10)
- `t_regla_en_flows` @ accion=cuarentena: **36.18** [30.29, 39.625] ms (n=10)
- `api_p95` @ accion=redireccion: **4.385** [2.7, 5.205] ms (n=10)
- `desviacion_timeout` @ accion=redireccion: **0.181** [0.0955, 0.241] s (n=10)
- `t_regla_en_flows` @ accion=redireccion: **33.52** [24.585, 36.85] ms (n=10)
- `api_p95` @ accion=restablecer: **4.38** [2.51, 5.18] ms (n=10)
- `api_p95` @ accion=tasa: **4.93** [3.78, 152.345] ms (n=10)
- `desviacion_timeout` @ accion=tasa: **0.099** [0.048, 0.213] s (n=10)
- `t_regla_en_flows` @ accion=tasa: **38.995** [31.145, 57.795] ms (n=10)
- `vecino_intacto` @ vecino: **1.0** [1.0, 1.0] bool (n=10)

## Criterios de aceptación del plan

- [INFO] api_p95: mediana ≤ 100 ms por acción (propuesto) → no evaluado automáticamente
- [INFO] t_regla_en_flows: mediana ≤ 200 ms por acción (propuesto) → no evaluado automáticamente
- [INFO] |desviacion_timeout|: mediana ≤ 1 s por acción → no evaluado automáticamente
- [INFO] vecino_intacto: 10/10 en cada acción → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
