# Cambios a los contratos (`contracts/CHANGES/`)

Un cambio a un esquema, a la OpenAPI o a la regla de tiempo **después de la
congelación** no reescribe silenciosamente el archivo: se registra aquí y lo
aprueba ORQ (regla 2 de `plan.md`).

## Formato (`<n>.md`)

- Fecha y agente o persona que propone el cambio.
- Contrato afectado y versión nueva (`$id` / `info.version`).
- **Motivo**: qué se aprendió o qué decisión de compuerta lo exige.
- Campos que cambian y ejemplos actualizados en consecuencia.
- Declaración: `make test-contracts` y `make test` deben pasar con los nuevos
  ejemplos; las tarjetas que lean el contrato se actualizan en `PLAN.yml`.

## Reglas

1. La versión del esquema sube; el ejemplo bajo `examples/` se actualiza en el
   mismo cambio y el generador de `tests/fakes/fixtures/` lo reproduce.
2. Ningún cambio debilita la guarda de rango `10.20.0.0/24` ni la regla de tiempo
   (`time-rule.md`); esas son verificaciones de contención.
3. Los productores y consumidores del contrato se listan en `contracts/README.md`
   y se avisa en `requests/` a los agentes dueños antes de fusionar.
