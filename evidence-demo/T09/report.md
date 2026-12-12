# Informe T09: Fidelidad de características: K-S por campo entre el extractor y la referencia

- **Modo**: DEMO (ventanas reescaladas, no publicable)
- **Tareas**: ['B1', 'B3']
- **Run**: T09-37740
- **Repeticiones**: 10 (fallos conservados en el CSV)

## Métricas (mediana [IC95] de las repeticiones válidas)

- `n_flujos` @ alineacion: **171.0** [171.0, 171.0] conteo (n=10)
- `D_ks` @ bytes: **0.0088** [0.0074, 0.0101] adimensional (n=100)
- `p_ks` @ bytes: **0.822757** [0.685175, 0.941785] adimensional (n=100)
- `D_ks` @ duracion_s: **0.0096** [0.00765, 0.011] adimensional (n=100)
- `p_ks` @ duracion_s: **0.738857** [0.578897, 0.914929] adimensional (n=100)
- `D_ks` @ iat_medio_ms: **0.0469** [0.0459, 0.04705] adimensional (n=100)
- `p_ks` @ iat_medio_ms: **0.0** [0.0, 0.0] adimensional (n=100)
- `D_ks` @ paquetes: **0.00585** [0.0038, 0.00725] adimensional (n=100)
- `p_ks` @ paquetes: **0.98526** [0.952373, 0.999829] adimensional (n=100)
- `D_ks` @ syn_rate: **0.389** [0.3881, 0.3909] adimensional (n=100)
- `p_ks` @ syn_rate: **0.0** [0.0, 0.0] adimensional (n=100)

## Criterios de aceptación del plan

- [INFO] para cada campo discriminante equivalente: IC95 de D_ks < 0,1 (umbral del plan original, ajustable en G1 vía CHANGES) → no evaluado automáticamente
- [INFO] los campos que no lo cumplan quedan clasificados en reports/feature_validation.md como aproximados o descartados, con su D informado → no evaluado automáticamente

## Desviaciones declaradas del modo demo

- Ventanas reescaladas según `bench/demo_profile.json`; **no publicable**, solo validación del arnés y del pipeline. Reejecutar sin `--demo` para evidencia completa.
