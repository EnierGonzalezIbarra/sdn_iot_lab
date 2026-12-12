# Informe T04: Servicios: latencia HTTP bajo carga y latencia MQTT de publicación a recepción

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['A5']
- **Run**: T04-31107
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `mqtt_lat_p50` @ mqtt|qos0|sin_tls: **0.416** [0.407, 0.423] ms (n=10)
- `mqtt_lat_p95` @ mqtt|qos0|sin_tls: **1.364** [1.032, 1.786] ms (n=10)
- `mqtt_lat_p50` @ mqtt|qos0|tls: **0.4815** [0.474, 0.492] ms (n=10)
- `mqtt_lat_p95` @ mqtt|qos0|tls: **1.908** [1.417, 2.0655] ms (n=10)
- `mqtt_lat_p50` @ mqtt|qos1|sin_tls: **0.4345** [0.425, 0.4425] ms (n=10)
- `mqtt_lat_p95` @ mqtt|qos1|sin_tls: **1.4885** [1.153, 1.837] ms (n=10)
- `mqtt_lat_p50` @ mqtt|qos1|tls: **0.4985** [0.495, 0.51] ms (n=10)
- `mqtt_lat_p95` @ mqtt|qos1|tls: **2.029** [1.8475, 2.399] ms (n=10)

## Criterios de aceptación del plan

- [INFO] http_p95: mediana ≤ 200 ms y http_tasa_error < 1 % (propuesto) → no evaluado automáticamente
- [INFO] mqtt_lat_p95 sin TLS: mediana ≤ 50 ms (QoS 0) y ≤ 80 ms (QoS 1) (propuesto) → no evaluado automáticamente
- [INFO] sobreprecio TLS: mediana de la diferencia pareada ≤ 30 ms de p95 (propuesto) → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
