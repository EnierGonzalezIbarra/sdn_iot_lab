# Informe T03: Caudal y latencia del datapath: reglas instaladas frente a línea base sin controlador

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A2', 'A4', 'A5']
- **Run**: T03-29416
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `caudal` @ con_controlador|tcp: **11024.18** [8470.98, 12266.335] Mbit/s (n=10)
- `rtt_p50` @ con_controlador|tcp: **3.8965** [3.551, 4.093] ms (n=10)
- `rtt_p95` @ con_controlador|tcp: **10.3345** [7.101, 14.347] ms (n=10)
- `jitter_udp` @ con_controlador|udp: **0.0035** [0.0015, 0.0115] ms (n=10)
- `perdida_udp` @ con_controlador|udp: **0.0** [0.0, 0.0] % (n=10)
- `rtt_p50` @ con_controlador|udp: **4.0465** [3.7025, 4.4005] ms (n=10)
- `rtt_p95` @ con_controlador|udp: **8.109** [7.056, 12.343] ms (n=10)
- `caudal` @ sin_controlador|tcp: **10975.755** [8331.005, 11270.015] Mbit/s (n=10)
- `rtt_p50` @ sin_controlador|tcp: **4.4095** [3.893, 4.9425] ms (n=10)
- `rtt_p95` @ sin_controlador|tcp: **9.142** [7.433, 17.67] ms (n=10)
- `jitter_udp` @ sin_controlador|udp: **0.0075** [0.002, 0.015] ms (n=10)
- `perdida_udp` @ sin_controlador|udp: **0.0** [0.0, 0.0] % (n=10)
- `rtt_p50` @ sin_controlador|udp: **3.9365** [3.593, 5.961] ms (n=10)
- `rtt_p95` @ sin_controlador|udp: **8.4965** [7.118, 22.692] ms (n=10)

## Criterios de aceptación del plan

- [INFO] ratio caudal (con_controlador / sin_controlador): mediana ≥ 0,95 en TCP (propuesto) → no evaluado automáticamente
- [INFO] Δperdida_udp: mediana ≤ 0,5 pp (propuesto) → no evaluado automáticamente
- [INFO] Δrtt_p95: mediana ≤ 1 ms (propuesto) → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
