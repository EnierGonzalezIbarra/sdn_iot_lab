# Metodología y descripción del laboratorio (borrador C9a)

**Estado: BORRADOR: cifras pendientes de corrida real.** Las compuertas humanas
se tratan como **asumidas, no ejecutadas**; en particular no hay aprobación de
G4 ni de G5. No se afirma verificación en hardware: todo lo que requiere el host
dedicado sigue pendiente y está registrado en `reports/pending-external-machine.md`.

## Diseño experimental

El protocolo se fija antes de medir. Cada prueba tiene un plan pre-registrado en
`bench/plans/`, escrito por el verificador independiente y congelado por hash en
la compuerta de aprobación de contratos. El arnés exige diez repeticiones válidas
por condición, con reinicio de estado antes de cada una y arrendamiento
exclusivo del laboratorio; ninguna prueba corre en paralelo. El orden de las
condiciones se baraja con la semilla maestra registrada en `env.json`, y cada
fila de `results.csv` conserva su semilla. El calentamiento se guarda marcado,
no se descarta, y las repeticiones fallidas quedan visibles con su estado y se
repiten aparte: no se eliminan valores atípicos.

Las mediciones corren contra componentes reales. El entorno queda descrito en
`env.json` y `versions.lock`, con kernel, gobernador de CPU, versiones, commit y
estado de sincronización de reloj; el arnés rechaza simuladores cuando se pide
publicación. Cada repetición escribe muestras crudas y una fila por métrica en
formato largo. El resumen lo genera un script: mediana, rango intercuartílico,
media, desviación e intervalo de confianza por bootstrap con semilla fija. El
análisis comparativo declarado es no paramétrico, con corrección por
comparaciones múltiples y tamaño del efecto; los resultados negativos también se
informan. Los cambios posteriores a la congelación van a `bench/plans/CHANGES/`
y se declaran aquí.

## Arquitectura del laboratorio

El plano de datos es Open vSwitch en el host con puentes de modo abierto y
namespaces de red unidos por veth; las reglas sobreviven a la caída del
controlador porque el puente se configura en modo de fallo seguro
intencionalmente. Los servicios IoT y el espejo se ejecutan en contenedores. El
controlador implementa reenvío, microsegmentación a partir del inventario de
dispositivos, rechazo de ARP suplantado, mitigación por API REST y estadísticas
multipart; la fuente de verdad es `contracts/devices.yml`. Suricata lee el puerto
espejo y el sensor consume sus alertas, correlaciona eventos y aplica políticas
de respuesta. El catálogo de ataques valida objetivo y tasa antes de ejecutar y
deja una fila de verdad de terreno por ejecución. Los namespaces no tienen ruta
por defecto: el aislamiento se comprueba con la comprobación de salida y el
interruptor general baja el laboratorio y desconecta interfaces.

## Trazabilidad de las cifras

Ninguna cifra del artículo se escribe a mano. Los cuadernos de `notebooks/`
leen los CSV de evidencia o el fixture sintético congelado, calculan las
estadísticas con semilla fija y escriben sus resultados en `runs/notebooks/`.
`paper/check_numbers.py` escanea este documento y el borrador en Word y exige que
cada cifra de resultado aparezca en `paper/numbers.json`, que asocia el número
con su cuaderno o CSV de origen. El manifest entregado está vacío porque aún no
existe corrida publicable: las cifras disponibles en `evidence-demo/` son de
demostración y no pueden trasladarse al artículo. La opción de construcción del
manifest a partir de esos CSV existe para validar el mecanismo, no para publicar
sus valores.

## Limitaciones

La evidencia disponible es de demostración: ventanas reescaladas según
`bench/demo_profile.json`, dataset sintético congelado en lugar de las capturas
reales previstas, y perfiles de dispositivo limitados por la memoria del equipo.
No sustituye a `evidence/`, generado en el host con el perfil completo. La
licencia y la descarga de las capturas reales dependen de la compuerta de
aprobación de datos y no se han realizado aquí. Tampoco se han ejecutado
comandos de laboratorio, Docker, OVS o namespaces, ni se ha verificado el
comportamiento en hardware. La auditoría de reproducción desde clon limpio y la
revisión de seguridad están marcadas como pendientes en sus informes. En
consecuencia, este borrador no contiene resultados cuantitativos: todas las
cifras están **pendientes de corrida real**.

## Referencias

Las afirmaciones sobre el plan, los runbooks, el informe de ejecución y el
esquema de evidencia se apoyan en los documentos locales listados en
`paper/refs.bib`. Solo se incluyen documentos verificables en el repositorio y
identificadores estándar exactos; no se citan exactitudes de trabajos previos
como línea base sin haberlas reproducido.
