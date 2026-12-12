# Informe T11: Extremo a extremo: detección y mitigación por modo (E5), carga (E6) y timeout (E7), más estabilidad de B7

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['B7', 'B8', 'B10']
- **Run**: T11-54262
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `t_deteccion` @ E5|modo=M0|ataque=mqtt_flood: **-1.0** [-1.0, -1.0] s (n=10)
- `t_mitigacion` @ E5|modo=M0|ataque=mqtt_flood: **-1.0** [-1.0, -1.0] s (n=10)
- `vecino_cuarentenado` @ E5|modo=M0|ataque=mqtt_flood: **0.0** [0.0, 0.0] bool (n=10)
- `t_deteccion` @ E5|modo=M1|ataque=mqtt_flood: **1.9355** [-1.0, 1.9605] s (n=10)
- `t_mitigacion` @ E5|modo=M1|ataque=mqtt_flood: **0.0315** [-1.0, 0.038] s (n=10)
- `vecino_cuarentenado` @ E5|modo=M1|ataque=mqtt_flood: **0.0** [0.0, 0.0] bool (n=10)
- `t_deteccion` @ E5|modo=M2|ataque=mqtt_flood: **1.889** [-1.0, 1.9495] s (n=10)
- `t_mitigacion` @ E5|modo=M2|ataque=mqtt_flood: **0.031** [-1.0, 0.033] s (n=10)
- `vecino_cuarentenado` @ E5|modo=M2|ataque=mqtt_flood: **0.0** [0.0, 0.0] bool (n=10)
- `t_deteccion` @ E5|modo=M3|ataque=mqtt_flood: **1.9325** [0.4655, 1.963] s (n=10)
- `t_mitigacion` @ E5|modo=M3|ataque=mqtt_flood: **0.035** [-0.484, 0.0375] s (n=10)
- `vecino_cuarentenado` @ E5|modo=M3|ataque=mqtt_flood: **0.0** [0.0, 0.0] bool (n=10)
- `t_deteccion` @ E6|carga=1x: **0.468** [-1.0, 1.946] s (n=10)
- `t_mitigacion` @ E6|carga=1x: **-0.4845** [-1.0, 0.037] s (n=10)
- `vecino_cuarentenado` @ E6|carga=1x: **0.0** [0.0, 0.0] bool (n=10)
- `t_deteccion` @ E6|carga=3x: **1.934** [-1.0, 1.9595] s (n=10)
- `t_mitigacion` @ E6|carga=3x: **0.0325** [-1.0, 0.036] s (n=10)
- `vecino_cuarentenado` @ E6|carga=3x: **0.0** [0.0, 0.0] bool (n=10)
- `t_deteccion` @ E6|carga=5x: **1.9495** [-1.0, 1.989] s (n=10)
- `t_mitigacion` @ E6|carga=5x: **0.033** [-1.0, 0.037] s (n=10)
- `vecino_cuarentenado` @ E6|carga=5x: **0.0** [0.0, 0.0] bool (n=10)
- `desviacion_caducidad` @ E7|timeout=10s: **8.1925** [-9.952, 8.2395] s (n=10)
- `t_deteccion` @ E7|timeout=10s: **1.9355** [-1.0, 3.4575] s (n=10)
- `t_mitigacion` @ E7|timeout=10s: **0.034** [-1.0, 0.038] s (n=10)
- `vecino_cuarentenado` @ E7|timeout=10s: **0.0** [0.0, 0.0] bool (n=10)
- `desviacion_caducidad` @ E7|timeout=5s: **1.5315** [-4.965, 8.143] s (n=10)
- `t_deteccion` @ E7|timeout=5s: **0.465** [-1.0, 1.945] s (n=10)
- `t_mitigacion` @ E7|timeout=5s: **-0.484** [-1.0, 0.035] s (n=10)
- `vecino_cuarentenado` @ E7|timeout=5s: **0.0** [0.0, 0.0] bool (n=10)
- `errores_sensor` @ estabilidad: **0.0** [0.0, 0.0] conteo (n=10)
- `ram_sensor` @ estabilidad: **-1.0** [-1.0, -1.0] MB (n=10)

## Criterios de aceptación del plan

- [INFO] t_deteccion ≤ 5 s y t_mitigacion ≤ 15 s a carga 1× (mediana, modos con respuesta; propuestos) → no evaluado automáticamente
- [INFO] vecino_cuarentenado: 0/10 en todas las condiciones → no evaluado automáticamente
- [INFO] |desviacion_caducidad|: mediana ≤ 1 s en los 4 timeouts → no evaluado automáticamente
- [INFO] estabilidad: 0 errores_sensor y RAM final ≤ inicial + 10 % en 10/10 → no evaluado automáticamente
- [INFO] los efectos de carga y timeout se informan como comparaciones con IC, no contra umbral → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
