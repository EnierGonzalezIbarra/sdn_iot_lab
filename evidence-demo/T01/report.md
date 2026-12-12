# Informe T01: Ciclo lab-up / lab-down: tiempo de arranque y limpieza

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A1', 'A2', 'A3']
- **Run**: T01-51625
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `restos` @ ciclo_completo: **3.0** [3.0, 3.0] conteo (n=10)
- `t_controlador_conectado` @ ciclo_completo: **8.093** [7.89, 11.3945] s (n=10)
- `t_ping_matriz` @ ciclo_completo: **0.5215** [0.5085, 0.552] s (n=10)

## Criterios de aceptación del plan

- [PASS] t_controlador_conectado: mediana ≤ 60 s (propuesto)
- [PASS] t_ping_matriz: mediana ≤ 180 s (propuesto)
- [INFO] restos: 0 en 10/10 (condición dura) → max restos=3

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
