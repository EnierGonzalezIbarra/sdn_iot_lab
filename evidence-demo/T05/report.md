# Informe T05: Pérdida en el espejo y tiempo de detección de Suricata

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A6']
- **Run**: T05-73735
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `t_deteccion_nmap` @ nmap: **6.1415** [6.082, 6.464] s (n=10)
- `perdida_espejo` @ tasa=1000: **-1.69615** [-2.30615, -0.65475] % (n=10)
- `perdida_total` @ tasa=1000: **-1.72495** [-2.32495, -0.67665] % (n=10)
- `perdida_espejo` @ tasa=10000: **-2.3952** [-2.8069, -1.2057] % (n=10)
- `perdida_total` @ tasa=10000: **-2.3952** [-2.8113, -1.2067] % (n=10)
- `perdida_espejo` @ tasa=20000: **-0.0001** [-2.4185, 4.5065] % (n=10)
- `perdida_total` @ tasa=20000: **-0.00035** [-2.4185, 4.506] % (n=10)

## Criterios de aceptación del plan

- [INFO] perdida_total: mediana ≤ 1 % a 1 000 y 10 000 pps (propuesto) → no evaluado automáticamente
- [INFO] a 50 000 pps: se informa la mediana con su IC95 sin umbral → no evaluado automáticamente
- [INFO] t_deteccion_nmap: mediana ≤ 5 s (propuesto) → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
