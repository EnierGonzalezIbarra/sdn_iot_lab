# Cambios a los planes pre-registrados (`bench/plans/CHANGES/`)

Un cambio a un plan **después de congelarse en G0** no edita el archivo original: se registra aquí.

## Formato (`<n>.md`)

- Fecha y autora o autor del cambio (agente y tarea).
- Plan afectado (T<nn>) y versión nueva que resulta.
- **Motivo**: qué se aprendió, qué falló o qué decisión de compuerta lo exige.
- Qué campos cambian (variables, niveles, umbrales, métricas).
- Declaración: `make check-prereg` exige que este archivo exista si el hash del plan o del script difiere del congelado, y el artículo declara el cambio en su sección de protocolo.

## Reglas

1. El archivo original del plan no se reescribe tras G0; la versión nueva se anota en su cabecera (`version:`) y el detalle vive aquí.
2. Los ajustes de umbrales que apruebe una compuerta (por ejemplo G1) también pasan por aquí, con el acta de la compuerta como motivo.
3. Ningún cambio puede eliminar repeticiones fallidas ya registradas ni borrar CSV: los datos históricos se conservan y la versión nueva aplica solo a corridas futuras.
