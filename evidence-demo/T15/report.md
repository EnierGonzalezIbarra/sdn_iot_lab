# Informe T15: Escala (10/50/100 dispositivos), recursos por componente y runbook seguido sin contexto

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A13', 'A14', 'S8']
- **Run**: T15-96622
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `cpu_p95` @ escala=100|componente=controller: **0.535** [0.28, 1.13] % (n=10)
- `ram_p95` @ escala=100|componente=controller: **34.54** [34.52, 34.74] MB (n=10)
- `cpu_p95` @ escala=100|componente=suricata: **1.6** [1.09, 3.24] % (n=10)
- `ram_p95` @ escala=100|componente=suricata: **45.08** [44.825, 45.22] MB (n=10)
- `cpu_p95` @ escala=10|componente=controller: **0.18** [0.14, 0.36] % (n=10)
- `ram_p95` @ escala=10|componente=controller: **34.26** [34.135, 34.44] MB (n=10)
- `cpu_p95` @ escala=10|componente=suricata: **1.435** [1.065, 2.335] % (n=10)
- `ram_p95` @ escala=10|componente=suricata: **43.525** [43.33, 43.68] MB (n=10)
- `cpu_p95` @ escala=50|componente=controller: **0.495** [0.3, 1.09] % (n=10)
- `ram_p95` @ escala=50|componente=controller: **34.435** [34.31, 34.68] MB (n=10)
- `cpu_p95` @ escala=50|componente=suricata: **1.71** [1.18, 2.65] % (n=10)
- `ram_p95` @ escala=50|componente=suricata: **45.29** [44.89, 46.12] MB (n=10)
- `runbook_exito` @ runbook: **1.0** [1.0, 1.0] bool (n=10)
- `t_runbook` @ runbook: **1.45** [1.35, 1.505] min (n=10)

## Criterios de aceptación del plan

- [INFO] a 100 dispositivos: cpu_p95 de Suricata ≤ 60 % y ram_p95 del sensor ≤ 2 GB (propuestos) → no evaluado automáticamente
- [INFO] runbook_exito: 10/10 y t_runbook mediana ≤ 120 min (propuesto) → no evaluado automáticamente
- [INFO] las curvas de escala se informan con IC (criterio de S8); el tablero de A13 muestra las mismas métricas sin paneles vacíos (puerta funcional aparte) → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
