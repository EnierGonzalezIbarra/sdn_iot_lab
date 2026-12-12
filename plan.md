# Plan de implementación por agentes de IA: laboratorio SDN para seguridad IoT

Nov 19, 2026 · @Enier González Ibarra

El laboratorio se construye en 7 olas, con 15 agentes (un orquestador, un verificador independiente, un revisor de seguridad y 12 constructores) que solo se comunican por el repositorio, y con 6 compuertas donde decide una persona. Cada tarea es una tarjeta con entradas, entregable y un comando de verificación que otro agente vuelve a ejecutar.

## Supuestos

- **Qué se implementa:** el laboratorio del [Plan laboratorio SDN seguridad IoT](https://claude.ai/artifact/ETJTr36GBR7akCQaTryTiU). Los identificadores de tarea (A1 a A14, B0 a B11, C0 a C9) son los de ese documento; aquí se les asigna agente, orden de ejecución y verificación automática. Si te referías al laboratorio con OPNsense, el modelo operativo es el mismo y cambian las tarjetas.
- **Entorno:** un host Linux dedicado, aprovisionado por una persona, con Docker, containerlab, Open vSwitch y KVM. Los agentes tienen shell, git y Docker en ese host; solo tienen Internet para instalar paquetes y descargar datasets en las olas 0 y 1.
- **Tiempos:** no estimo tiempo de reloj, porque depende del host y de cuántos agentes corran en paralelo. Los límites de intentos y de horas por tarea son propuestas para ajustar.
- **Umbrales de verificación:** son los propuestos en el plan original (por ejemplo, 95 % de alertas correlacionadas y D < 0,1 en K-S); se ajustan en la compuerta G1 y cada ajuste se registra en `bench/plans/CHANGES/` con su motivo.
- **Lo que no delegan las personas:** aprobar contratos y licencias de datos, decidir la plataforma tras la prueba previa, autorizar o rechazar malware real, revisar resultados y aprobar el artículo.

## Agentes y directorios que poseen

Cada agente escribe solo en sus directorios; lo demás lo pide por escrito al dueño. Las tareas A1 a C9 son las del plan.

| Agente | Rol | Tareas | Directorios propios | Permisos especiales |
| --- | --- | --- | --- | --- |
| ORQ | Orquestador: mantiene `PLAN.yml`, redacta contratos y simuladores, fusiona ramas, abre y cierra compuertas | W0.1 a W0.3 | `contracts/`, `PLAN.yml`, `requests/` | Fusiona en la rama principal; no implementa funciones |
| VER | Verificador independiente: escribe las pruebas antes de implementar y las vuelve a ejecutar en un worktree limpio | W0.4, V1 | `verify/`, `evidence/` | Solo lectura sobre el código de los demás |
| REV-SEG | Revisor de seguridad y contención | V2 | `reports/security-review.md` | Lee los registros de todos los agentes |
| AG-NET | Host, prueba previa SDN, topología | A1, A2, A3 | `infra/` (host y topología) | Privilegios de red en el host |
| AG-CTL | Aplicación del controlador, API de mitigación, estadísticas, pruebas del plano de control | A4, A9, A10, A12, S7 | `controller/`, `tests/controlplane/` | Privilegios de red en el host |
| AG-SVC | Servicios IoT y honeypot | A5 | `infra/services/` | Contenedores |
| AG-DET | Suricata, lector de alertas, correlación | A6, A7, A8 | `infra/suricata/`, `sensor/src/suricata_feed.py`, `sensor/src/correlate.py` | Puerto espejo |
| AG-POL | Política de respuesta | A11 | `sensor/src/policy.py` | Ninguno |
| AG-OBS | Observabilidad, coste, escala, runbook | A13, A14, S8 | `infra/observability/`, `docs/runbook.md` | Lectura de métricas |
| AG-ML | Datos, entrenamiento, inferencia y experimentos de ML | B0, B1, B4, B5, B9, B11 | `data/`, `models/`, `sensor/src/preprocess.py`, `sensor/src/inference.py`, `notebooks/` de ML | Descarga de datasets en las olas 0 y 1 |
| AG-SENSOR | Extractor, validación, métricas, integración y detector sobre contadores | B2, B3, B6, B7, B8, B10 | `sensor/` (resto), `Dockerfile` | `NET_RAW` y `NET_ADMIN` en su contenedor |
| AG-DEV | Mini-laboratorio y emuladores de dispositivos | C0, C1 | `dev/`, `devices/` | Contenedores |
| AG-ATK | Catálogo de ataques, variantes y reproducción de malware | C2, C3, C4 | `attacks/` | Solo dentro de los rangos del laboratorio |
| AG-EVAL | Orquestador de corridas, dataset propio, marco de evaluación y experimentos | C5, C6, C7, C8 | `eval/`, `runs/`, `data/lab_v1/`, `notebooks/` de evaluación | Lanza corridas con el laboratorio arrendado |
| AG-DOC | Metodología y artículo | C9a, C9b | `paper/` | Ninguno |

Un agente puede ejecutar en serie las tareas de su ola; si una ola es crítica, se lanzan dos instancias del mismo agente sobre tareas distintas.

## Reglas de coordinación

1. **El repositorio es el bus.** Los agentes no se hablan: leen y escriben commits, `PLAN.yml`, contratos e informes de entrega.
2. **Contratos primero.** La ola 0 fija los esquemas y los simuladores (`FakeController`, muestras de EVE, flujos y estadísticas). Un cambio posterior se pide en `contracts/CHANGES/<n>.md`; solo ORQ lo aprueba, sube la versión del esquema y actualiza las tarjetas de los agentes afectados.
3. **Propiedad por directorio.** `CODEOWNERS` impide que un agente toque lo ajeno. Si necesita algo de otro, lo pide en `requests/`.
4. **Una rama y un worktree por tarea:** `wp/<id>-<agente>`. Solo ORQ fusiona, y solo cuando VER pasó la verificación.
5. **Simuladores primero.** Una tarea que depende de algo aún no construido usa el simulador declarado en su tarjeta (`usa_mocks`) y repite sus pruebas con el componente real cuando exista.
6. **Arrendamiento del laboratorio.** `make lease` (con `flock`) permite que un solo agente a la vez levante la topología completa. Los entornos pequeños de OVS usan un prefijo por agente en puentes y subredes para no chocar. El arrendamiento caduca solo y se libera al terminar.
7. **Presupuesto y escalado.** Cada tarea trae límites (propuesta: 5 intentos por el mismo fallo y 4 horas de trabajo). Al agotarlos, el agente escribe `reports/<id>-bloqueo.md` y ORQ reasigna o escala a una persona.
8. **Nada está hecho sin evidencia.** Cada entrega adjunta el informe de entrega y el directorio `evidence/<tarea>/` completo; `make check-evidence` falla si falta cualquier archivo del esquema.
9. **Cada sesión empieza y termina igual.** Empieza leyendo su tarjeta, `PLAN.yml` y los contratos que la tarjeta lista; termina actualizando su estado en `PLAN.yml`.

## Mapa de olas

&#91;embedded content: carriles por agente × 7 olas, 6 compuertas humanas\]

Cada columna es una ola y cada fila un carril de agentes; las líneas punteadas son compuertas humanas. Dentro de una ola las tareas no dependen entre sí, y ninguna ola empieza hasta que se abre la compuerta anterior (la ola 2 arranca tras G1, la 4 tras G2).

## Evidencia reproducible y protocolo experimental

El laboratorio es la base de un artículo científico, así que "terminado" significa que otra persona puede repetir el trabajo y obtener mediciones equivalentes. Ninguna tarea pasa a "verificado" sin runbook, documentación, mediciones reales y CSV. Las cifras del artículo salen solo de esos CSV.

### Reglas

- **Pruebas reales.** Los simuladores (`FakeController` y similares) sirven para desarrollar en las olas 0 y 1. Los datos publicables se miden contra los componentes reales: Open vSwitch, controlador, Suricata y sensor. El arnés marca cada fila con `real=true` y, con `PUBLISH=1`, se niega a ejecutar contra un simulador.
- **Diseñar antes de medir.** VER escribe un plan por prueba en `bench/plans/<prueba>.yml` (hipótesis, variables y niveles, métrica, duración de cada repetición, criterio de aceptación y análisis estadístico) y lo congela con su hash en G0. Cada prueba tiene su script versionado en `bench/tests/` (Python) o `bench/k6/` (k6) y el plan pre-registrado guarda su hash: `make check-prereg` falla si el commit del plan no es anterior al primer CSV o si el script no coincide con el hash registrado. Un cambio posterior va en `bench/plans/CHANGES/` con su motivo y se declara en el artículo; los ajustes de umbrales que aprueba una compuerta (por ejemplo G1) pasan por ahí también.
- **Diez repeticiones por condición.** Las 10 repeticiones aplican a toda medición del catálogo y a toda cifra que vaya al artículo; las verificaciones funcionales (contratos, `verify`, smoke, matriz de ping) no son mediciones y corren una vez por commit. Cada repetición parte de un estado limpio (`make reset-lab`), con el orden de las condiciones aleatorizado con una semilla registrada. El calentamiento se marca con `warmup=1` y no se borra. La duración de cada repetición la fija el plan pre-registrado; las pruebas de estabilidad (C1 en T12, B7 en T11) usan repeticiones de 1 h y se planifican en ventanas nocturnas. Diez es el mínimo pedido; no es una potencia calculada, y cada plan declara qué diferencias puede detectar con ese n.
- **Los fallos se conservan.** Una repetición que falla queda en el CSV con `estado=fallo` y se repite aparte; la prueba exige 10 repeticiones válidas y todas las fallidas siguen visibles. Ningún valor atípico se elimina.
- **Todo en CSV.** Cada repetición guarda sus muestras crudas y una fila por métrica en el formato largo de abajo. `summary.csv` lo genera un script (mediana, rango intercuartílico, media, desviación y intervalo de confianza del 95 % por bootstrap), nunca a mano.
- **Herramientas.** Python (`pandas`, `scapy`, `paho-mqtt`, `subprocess`) para el arnés y las pruebas del plano de datos y de ML; k6 para HTTP y la API REST del controlador. El arnés ejecuta k6 y convierte su salida al mismo esquema CSV. Las cargas que scapy no sostiene (iperf3 en T03, tcpreplay en T05, tshark en B1) las lanzan y miden scripts del arnés; sus versiones quedan en `versions.lock` y su papel queda declarado en el plan de la prueba.
- **Entorno registrado.** `env.json` guarda núcleo, CPU, gobernador de frecuencia, versiones (`versions.lock`, con las imágenes de contenedor fijadas por digest), commit y estado de la sincronización de reloj. Las pruebas de rendimiento fijan CPU y no corren dos a la vez (`make lease`).
- **Análisis fijado de antemano.** Las comparaciones entre condiciones (por ejemplo los modos de política M0 a M3) usan una prueba no paramétrica con tamaño del efecto y corrección por comparaciones múltiples, tal como lo declare el plan. Los resultados negativos también se informan.

### Qué contiene `evidence/<tarea>/`

```text
evidence/<tarea>/
  runbook.md          pasos para reproducir desde un clon limpio
  README.md           qué es el componente, cómo se configura, decisiones y límites
  plan.yml            enlace al plan pre-registrado y su hash
  env.json            entorno y versiones
  commands.log        comandos ejecutados y su código de salida
  raw/<prueba>_rep01.csv ... rep10.csv   muestras crudas por repetición
  results.csv         una fila por repetición, condición y métrica
  summary.csv         generado por script a partir de results.csv
  figures/            figuras generadas desde summary.csv
  report.md           resultado frente al criterio, desviaciones del plan
  manifest.sha256     hash de todos los archivos anteriores
```

### Runbook de cada tarea

- Objetivo y qué evidencia produce.
- Precondiciones: ola, tareas previas, versiones, recursos del host.
- Pasos numerados con el comando exacto y la salida esperada.
- Limpieza y vuelta atrás (`make reset-lab`).
- Fallos conocidos y cómo diagnosticarlos.
- Duración medida de la ejecución completa.

Un runbook no vale hasta que un agente sin contexto previo lo sigue y reproduce el resultado (el mismo criterio de A14 se aplica a una muestra de tareas en cada compuerta).

### Esquema de `results.csv`

```csv
run_id,prueba,tarea,commit,repeticion,condicion,metrica,valor,unidad,warmup,real,estado,semilla,inicio_utc,fin_utc,notas
T02-a4-2f9c1e,T02,A4,2f9c1e,1,pkt_in_100s,latencia_p95,12.4,ms,0,true,ok,4711,2026-11-24T14:02:11Z,2026-11-24T14:03:11Z,
```

Los valores del ejemplo son ilustrativos: muestran el formato, no un resultado.

### Catálogo de pruebas

Se diseñan en W0.5 y se ejecutan 10 veces cada una. La duración de cada repetición la declara el plan pre-registrado: 1 h para las pruebas de estabilidad (C1 en T12, B7 en T11). Los niveles de carga, duraciones y tasas son propuestas que cada plan pre-registrado puede ajustar antes de G0.

| Prueba | Tareas | Herramienta | Qué se mide y niveles propuestos |
| --- | --- | --- | --- |
| T00 | Todas | Python | `make verify WP=<id>` repetido 10 veces: duración y resultado, para detectar pruebas inestables. Es la medición de las tareas sin componente medible (W0.x, A1, C9) |
| T01 | A1, A2, A3 | Python (`subprocess`, `ovs-vsctl`) | Ciclo `lab-up` y `lab-down`: tiempo hasta controlador conectado y hasta matriz de `ping` completa; restos tras `lab-down` |
| T02 | A4 | Python (`scapy`) | Latencia de `packet-in` a `flow-mod` (p50, p95, p99) y errores a 10, 100 y 500 `packet-in` por segundo; ARP suplantado descartado (sí o no) |
| T03 | A2, A4, A5 | `iperf3` y Python | Caudal y latencia del datapath con reglas instaladas frente a una línea base sin controlador, en TCP y UDP |
| T04 | A5 | k6 y Python (`paho-mqtt`) | HTTP: 50 usuarios virtuales durante 60 s, latencia p95 y errores. MQTT: latencia de publicación a recepción con QoS 0 y 1, con y sin TLS |
| T05 | A6 | `tcpreplay` y Python | Pérdida en el espejo: paquetes enviados, vistos en el puerto espejo y procesados por Suricata a 1 000, 10 000 y 50 000 paquetes por segundo; tiempo de detección de un escaneo nmap |
| T06 | A7, A8 | Python | Correlación: eventos por segundo sostenidos hasta 1 000 y exactitud sobre casos con respuesta conocida |
| T07 | A9 | k6 (API REST) y Python | Latencia de cada acción (cuarentena, límite de tasa, redirección, bloqueo, restablecer); tiempo hasta que la regla aparece en `dump-flows`; diferencia entre el timeout pedido y la caducidad real |
| T08 | A10 | Python | Coste del sondeo de estadísticas a 1, 5 y 10 s: CPU del controlador y error de los contadores frente a `dump-ports` |
| T09 | B1, B3 | Python | Fidelidad de características: K-S por campo entre NFStream y la referencia, con 10 remuestreos de semillas distintas |
| T10 | B4, B5, B9 | Python | Entrenamiento con 10 semillas: macro-F1, recall por clase y FPR con división por captura; latencia de inferencia p95 a 1, 100 y 1 000 flujos |
| T11 | B7, B8, B10 | Python | Extremo a extremo: tiempo de detección y de mitigación por ataque en los modos M0 a M3; 5 niveles de carga y 4 valores de timeout (E6, E7); estabilidad de B7: 1 h por repetición sin errores ni fuga de memoria |
| T12 | C1, C2, C3, C4 | Python | Generadores: periodo medido frente a la ficha del dispositivo; tasa de alerta de Suricata por ataque y por variante; diferencia de flujos del replay de malware frente al PCAP; estabilidad de C1: 1 h con 20 dispositivos por repetición (errores < 1 %) |
| T13 | B11, C5, C6, C8 | Python | Falsos positivos por hora con tráfico benigno y recall por escenario (S1 a S6); balance y división del dataset propio |
| T14 | A12, S7 | Python | Fallo del plano de control: caída y latencia del controlador; efecto sobre la detección y sobre las cuarentenas ya instaladas |
| T15 | A13, A14, S8 | Python y k6 | Escala de 10, 50 y 100 dispositivos: CPU y RAM de Suricata, sensor y controlador; el runbook de A14 seguido por un agente sin contexto (tiempo y éxito) |

Toda tarea de las olas 1 a 6 enlaza al menos una prueba del catálogo en su tarjeta; las que no tienen otra usan T00.

## Tareas por ola

Las tareas de una misma ola no dependen entre sí y se lanzan en paralelo. La columna *Verificación* es lo que VER ejecuta con `make verify WP=<id>`; el detalle de cada criterio está en la tarea correspondiente del plan.

### Ola 0: contratos, simuladores y pruebas

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| W0.1 | ORQ | nada | Repositorio con estructura de directorios, `CODEOWNERS`, `Makefile` raíz y CI local | `git clone` y `make test` terminan en 0 |
| W0.2 | ORQ | W0.1 | `contracts/` con inventario `devices.yml`, esquemas de flujo, alerta, ground truth, decisión y estadísticas OpenFlow, OpenAPI del controlador y regla de tiempo, con un ejemplo de cada uno | `make test-contracts` valida todos los ejemplos con `jsonschema` |
| W0.3 | ORQ | W0.2 | Simuladores: `FakeController`, muestras sintéticas de EVE, flujos y estadísticas, `tools/clock_check.sh` | Las pruebas de contrato pasan contra `FakeController` |
| W0.4 | VER | W0.2 | Un `verify/<id>.sh` por cada tarea, escrito antes de implementar | `make verify WP=<id>` existe para todas y falla en rojo hasta que se implementan |

**W0.5** (VER, depende de W0.2): `bench/lib/harness.py` (10 repeticiones, reinicio de estado, semilla, `env.json`, escritura de CSV, rechazo de simuladores con `PUBLISH=1`), los scripts de cada prueba en `bench/tests/` y `bench/k6/`, los planes pre-registrados `bench/plans/T00` a `T15` con el hash de su script, `make check-prereg` y `make check-evidence`. Verificación: el arnés ejecutado sobre una prueba de juguete produce 10 repeticiones válidas con CSV y rechaza una con 9; `check-prereg` rechaza un CSV sin plan previo o con un script cuyo hash no coincide.

**Compuerta G0** (persona): aprueba contratos y host, y confirma las licencias de CICIoT2023 e IoT-23.

### Ola 1: piezas que no necesitan el laboratorio

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| A1 | AG-NET | nada | `infra/README-host.md`, `make host-check`, `versions.lock` | `make host-check` sale con 0 y confirma OVS, KVM y recursos |
| A2 | AG-NET | A1 | `infra/spike-sdn.md` con topología mínima containerlab + OVS + controlador de ejemplo | `ovs-vsctl show` con `is_connected: true`; flujo visible en `ovs-ofctl dump-flows`; resultado de la prueba de medidor y de compatibilidad de os-ken registrado |
| A7 | AG-DET | W0.3 | `sensor/src/suricata_feed.py` | 20 o más muestras por formato, incluidas mal formadas; 1 000 eventos por segundo sin pérdida |
| A11 | AG-POL | W0.3 | `sensor/src/policy.py` y pruebas por tabla | Cobertura de al menos 90 %; prueba de propiedad: ninguna decisión actúa sobre un dispositivo fuera de `devices.yml` |
| B0 | AG-ML | W0.2 | Entorno con versiones fijas, descarga de CICIoT2023 e IoT-23, `data/README.md` | `make ml-env` importa todo; SHA-256 y tamaños registrados |
| B2 | AG-SENSOR | W0.2 | `sensor/src/capture.py`, `docs/feature-mapping.md` | Pruebas por campo con PCAP hechos con `scapy`; salida valida contra el esquema de flujo |
| C0 | AG-DEV | W0.2 | `dev/docker-compose.yml` | `make dev-up` y script de humo: MQTT, DNS y alerta de Suricata ante un escaneo |
| C7 | AG-EVAL | W0.2 | `eval/metrics.py` | Un escenario de juguete con respuesta calculada a mano se reproduce exacto |
| C9a | AG-DOC | nada | Borrador de metodología y descripción del laboratorio en `paper/` | Toda afirmación tiene fuente en `paper/refs.bib`; VER comprueba una muestra; ninguna cifra sin fuente |

**Compuerta G1** (persona): decide plataforma (containerlab + OVS o Mininet) y controlador a partir de `spike-sdn.md`, revisa la guarda de ataques y ajusta los umbrales.

### Ola 2: laboratorio base y generadores

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| A3 | AG-NET | A2, G1 | `infra/topology.yml`, `make lab-up`, `make lab-down` | Matriz de `ping` esperada; `lab-down` no deja contenedores ni puentes |
| A4 | AG-CTL | A2, G1 | `controller/app/base.py` (reenvío y microsegmentación por inventario) | Un dispositivo llega a su broker y no a otro dispositivo; un ARP suplantado se descarta y se registra; 100 `packet-in` por segundo sin errores |
| A5 | AG-SVC | W0.2 | `infra/services/*` | `make services-check`: MQTT con y sin TLS, DNS, NTP, descarga HTTP y conexión al honeypot |
| A8 | AG-DET | A7 | `sensor/src/correlate.py` | Casos sintéticos con respuesta exacta (sentido invertido, ventana límite, dos alertas por flujo) |
| B1 | AG-ML | B0, B2 | `data/pipeline/`, `docs/labeling.md` | Conteo de flujos por clase frente a los registros originales con la diferencia explicada; 50 flujos que VER contrasta con el PCAP usando `tshark` |
| B6 | AG-SENSOR | W0.2 | `sensor/src/metrics.py` | `curl :9100/metrics` contiene todos los nombres acordados; el registro valida con el esquema de decisión |
| C1 | AG-DEV | C0 | `devices/` y perfiles de tráfico | Puerta funcional: 1 hora con 20 dispositivos sin errores; la medición (errores < 1 % y periodo dentro del 5 % de la ficha) sale de T12 con 10 repeticiones de 1 h |
| C2 | AG-ATK | C0 | `attacks/`, `attacks/catalog.md` y guarda de seguridad | Cada ejecución deja una fila válida de ground truth; un objetivo fuera de rango aborta (lo prueban VER y REV-SEG) |
| C3 | AG-ATK | C0 | `attacks/malware/replay.py` | El replay de una familia de IoT-23 produce flujos que difieren menos de 1 % del PCAP original, con la etiqueta correcta |

### Ola 3: laboratorio vivo

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| A6 | AG-DET | A3, A7 | `infra/suricata/`, reglas con hash, `make mirror-on` | Un escaneo con nmap genera alerta en `eve.json`; diferencia de flujos entre espejo y conmutador < 1 %; hash estable tras reiniciar |
| A9 | AG-CTL | A4 | `controller/app/mitigation.py` y OpenAPI | Cada acción aparece en `dump-flows`, caduca por timeout y un dispositivo vecino sigue funcionando; el mismo test pasa contra `FakeController` y contra el real |
| A10 | AG-CTL | A4 | `controller/app/stats.py` | Contadores iguales a los de `dump-ports` (< 1 %); informe de coste a 1, 5 y 10 s |
| A13 | AG-OBS | A6 | `infra/observability/` y tablero de Grafana | Con un exportador falso todos los paneles muestran datos; ninguno vacío con el sensor real |
| B3 | AG-SENSOR | B1, B2 | `reports/feature_validation.md` | Cada campo clasificado como reproducido, aproximado o descartado; K-S con D < 0,1 en los equivalentes más discriminantes |
| B4 | AG-ML | B1 | `notebooks/01_train.ipynb`, `models/<versión>/`, `preprocess.py` | División por captura; la matriz del cuaderno y la de `preprocess.py` tienen el mismo hash; métricas con FPR |
| C4 | AG-ATK | C2 | `attacks/variants/` | Cada variante genera menos alertas que su versión por defecto, o se descarta |
| C5 | AG-EVAL | C1, C2, A3 | `eval/run.py` y `eval/label.py` | Una corrida de prueba produce un manifiesto completo y el 100 % de los flujos dentro de una ventana de ataque queda etiquetado como ataque |

**Compuerta G2** (persona, tras `make smoke-lab` y `make verify-egress` en verde): un ataque desde el nodo atacante produce alerta de Suricata, flujos desde el espejo y una fila de ground truth. La persona autoriza o rechaza la ruta de malware real (por defecto, rechazada) y la recolección del dataset.

### Ola 4: sensor completo

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| B5 | AG-ML | B4 | `sensor/src/inference.py`, `reports/latency.md` | Coincide con el cuaderno (1e-6); latencia p95 a 1, 100 y 1 000 flujos |
| B7 | AG-SENSOR | B2, B5, B6, A8, A9, A11 | Imagen `ids-sensor:<sha>` y `docker-compose.dev.yml` | El replay de un ataque etiquetado genera decisiones en el registro; sin `privileged`; la estabilidad (1 h por repetición sin errores ni fuga de memoria) se mide en T11 con 10 repeticiones |
| B8 | AG-SENSOR | B1, A10 | `sensor/src/ofstats_detector.py` y cuaderno de S6 | Reproducible con semilla; compara con el detector sobre el espejo |
| B9 | AG-ML | B4 | `notebooks/E3_dia_cero.ipynb` | Ejecución completa; el FPR se informa junto al recall |
| A12 | AG-CTL | A4, A9 | `tests/controlplane/` | Puerta funcional por escenario; la medición (T14) usa 10 repeticiones |
| A14 | AG-OBS | A3 a A9 | `make reset-lab`, `make smoke`, `docs/runbook.md` | Un agente nuevo, sin contexto previo, levanta el laboratorio solo con el runbook |
| C6 | AG-EVAL | G2, C5 | `data/lab_v1/` y `DATASHEET.md` | Balance de clases, división por corrida sin solapamiento, SHA-256; B lo carga con `preprocess.py` |

**Compuerta G3** (persona, tras `make smoke-response` en verde): una inundación MQTT produce una decisión, una regla instalada que caduca y un dispositivo vecino intacto. La persona revisa el registro de decisiones de ese ataque de principio a fin.

### Ola 5: experimentos

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| B10 | AG-SENSOR | B7 | Cuadernos de E6 y E7 | Al menos 5 niveles de carga y 4 valores de timeout; resultado repetible |
| B11 | AG-ML | C6, B4, B7 | Cuaderno de E1 y E2 | División por corrida; FPR por hora |
| C8 | AG-EVAL | G3, C4, C7, A13, B8 | Cuadernos de S1 a S6 y `reports/comparacion.md` | Cada cuaderno se ejecuta desde `runs/`; 10 repeticiones por escenario (T13); tasas con intervalos |
| S7 | AG-CTL | A12, G3 | `reports/controlplane.md` | 10 repeticiones (T14); efecto sobre la detección y sobre las cuarentenas ya instaladas |
| S8 | AG-OBS | A13, B10 | `reports/escala.md` | 10, 50 y 100 dispositivos; CPU y RAM de Suricata, sensor y controlador |

**Compuerta G4** (persona): revisa resultados y congela datos y modelos con su hash antes de redactar.

### Ola 6: cierre

| Tarea | Agente | Depende de | Entregable | Verificación |
| --- | --- | --- | --- | --- |
| C9b | AG-DOC | G4 | Artículo en Word con figuras generadas desde los cuadernos | `paper/check_numbers.py`: cada cifra del texto se traza a un cuaderno; limitaciones declaradas |
| V1 | VER | G4 | `reports/audit.md` | Desde un clon limpio se reejecutan los cuadernos y `make smoke`; mismos resultados con la misma semilla |
| V2 | REV-SEG | G4 | `reports/security-review.md` | Los registros confirman que ninguna corrida salió del rango del laboratorio |

**Compuerta G5** (persona): aprueba el artículo y la entrega con la auditoría V1 y V2 sin hallazgos abiertos.

## Compuertas humanas

Una compuerta no se abre sola: el orquestador solo la propone cuando su criterio automático está en verde.

| Compuerta | Cuándo | Qué decide la persona | Criterio automático previo |
| --- | --- | --- | --- |
| G0 | Fin de la ola 0 | Aprueba contratos y host; confirma las licencias de CICIoT2023 e IoT-23 | `make test-contracts` en verde y `verify/` existe para todas las tareas |
| G1 | Fin de la ola 1 | Elige plataforma y controlador según `spike-sdn.md`; revisa la guarda de ataques; ajusta umbrales | Tareas de la ola 1 verificadas por VER |
| G2 | Fin de la ola 3 | Autoriza o rechaza el malware real (por defecto, rechazado) y la recolección del dataset | `make smoke-lab` y `make verify-egress` en verde |
| G3 | Fin de la ola 4 | Revisa el registro de decisiones de un ataque de principio a fin | `make smoke-response` en verde |
| G4 | Fin de la ola 5 | Revisa resultados y congela datos y modelos con su hash | Todos los cuadernos ejecutados por script |
| G5 | Fin de la ola 6 | Aprueba el artículo y la entrega | Auditorías V1 y V2 sin hallazgos abiertos |

**Parada general:** si cualquier agente, o la revisión de registros, detecta un paquete fuera del rango del laboratorio, se ejecuta `make panic` y todos los agentes se detienen hasta que una persona lo revise.

## Verificación y control de calidad

El riesgo mayor de trabajar con agentes es que declaren "listo" algo que no lo está. Por eso quien escribe una función no escribe su prueba de aceptación ni la ejecuta para darla por buena.

- **Pruebas antes que código.** VER escribe `verify/<id>.sh` en la ola 0. Los constructores no pueden modificarlas (lo impone `CODEOWNERS`); si una prueba es incorrecta, piden el cambio y VER lo hace.
- **Dos llaves.** El constructor entrega; VER vuelve a ejecutar en un worktree limpio; ORQ solo fusiona con ambas.
- **Pirámide de pruebas:** unitarias con `pytest`, de contrato con `jsonschema`, de integración con `make verify WP=<id>`, de sistema con `make smoke-lab` y `make smoke-response`, y de reproducibilidad con la auditoría V1.
- **Evidencia.** `evidence/<id>/` en el formato de arriba es el único formato: el commit queda registrado en `env.json` y `results.csv`, y `manifest.sha256` cubre el resto. `make check-evidence` falla si falta cualquier archivo. Sin ese directorio la tarea no puede pasar a "verificado".
- **Hechos externos comprobados, no recordados.** Los puntos por verificar del plan (compatibilidad de os-ken con aplicaciones de Ryu, soporte de medidores en OVS, pérdidas de Suricata sobre el espejo, características reproducibles de CICIoT2023) se cierran en `docs/verified-facts.md` con la salida del comando que los demuestra.
- **Números solo de cuadernos ejecutados.** Ninguna cifra del artículo o de los informes se escribe a mano; `paper/check_numbers.py` la traza a un cuaderno con semilla fija.
- **Pruebas inestables.** Puerta rápida de desarrollo: una prueba se ejecuta 3 veces seguidas y si falla una se trata como fallo; no es una medición ni genera CSV. La medición de estabilidad es T00, con 10 repeticiones.
- **Intentos de romperlo.** VER prueba casos hostiles: objetivo fuera de rango, flujo mal formado, dispositivo fuera del inventario, controlador caído.
- **Contra las trampas.** Se prohiben `skip`, umbrales editados y pruebas desactivadas; VER revisa el diff de `verify/` en cada fusión y, por muestreo, introduce un defecto a propósito para comprobar que la prueba lo detecta.

## Seguridad y contención

El laboratorio ejecuta herramientas de ataque, así que la contención se comprueba con pruebas y no se da por supuesta.

- **Host aislado.** Un host o máquina virtual dedicado; la red del laboratorio no tiene ruta por defecto. `make verify-egress` falla si cualquier paquete sale del rango; se ejecuta al arrancar el laboratorio y antes de cada corrida.
- **Internet de los agentes.** Solo en las olas 0 y 1, mediante lista de destinos permitidos, para instalar paquetes y descargar datasets. Después se bloquea.
- **Guarda del ejecutor de ataques.** `attacks/run.py` rechaza objetivos fuera de los pools de `devices.yml` y limita la tasa; VER y REV-SEG la prueban con objetivos fuera de rango.
- **Malware real.** Desactivado por defecto. Solo se habilita con `approvals/malware.yml` firmado por una persona en G2, en una máquina aparte con instantánea, siguiendo la pista descrita en el plan, y con la prueba de no salida al inicio de cada corrida. REV-SEG la revisa antes y después.
- **Registro de todo.** Cada agente deja `logs/agents/<agente>.log` con sus comandos; el agente no puede borrarlo y REV-SEG lo revisa.
- **Interruptor.** `make panic` baja el laboratorio y desconecta las interfaces; cualquier agente o persona puede activarlo.
- **Sin secretos reales.** Las credenciales son solo las de pruebas del laboratorio.
- **Límites de recursos** por agente y arrendamiento del laboratorio, para que un agente no deje sin recursos a los demás.
- **Datasets.** No se redistribuyen datos derivados sin la confirmación de licencias de G0.

## Plantillas

### Tarjeta de tarea (`wp/<id>.yml`)

Cada agente trabaja solo con su tarjeta, `PLAN.yml` y los contratos que la tarjeta lista. Los límites son propuestas.

```yaml
id: A4
titulo: Aplicación base del controlador con microsegmentación por inventario
agente: AG-CTL
ola: 2
depende_de: [A2, G1]
usa_mocks: [FakeController]
lee:
  - contracts/devices.yml
  - contracts/openapi-controller.yaml
  - infra/spike-sdn.md
escribe:
  - controller/app/base.py
  - controller/tests/
no_toca: [verify/, contracts/, infra/]
entregable: Reenvío y microsegmentación; solo se permiten los destinos de devices.yml
hecho_cuando:
  - make verify WP=A4 termina en 0
  - evidence/A4/ completo y make check-evidence en 0, con el commit registrado en env.json
limites: {intentos_por_fallo: 5, horas_de_trabajo: 4}
escala_a: ORQ
```

### Prompt base de un agente constructor

```text
Eres AG-CTL. Tu única tarea es el WP A4, descrito en wp/A4.yml.
Lee primero: wp/A4.yml, PLAN.yml y los contratos que la tarjeta lista.
Escribe solo en las rutas de "escribe". No toques verify/ ni contracts/.
Trabaja en un worktree propio, en la rama wp/A4-ag-ctl.
Usa los simuladores de "usa_mocks" mientras el componente real no exista.
Termina solo cuando make verify WP=A4 pase y hayas guardado la evidencia.
No afirmes que algo está verificado sin la salida del comando que lo demuestra.
Si fallas 5 veces seguidas por la misma causa, para y escribe
reports/A4-bloqueo.md: qué intentaste, el error, tu hipótesis y qué decisión necesitas.
```

### Estado compartido (`PLAN.yml`)

```yaml
version: 1
ola_actual: 2
compuertas: {G0: aprobada, G1: aprobada, G2: pendiente}
estados: [pendiente, en_curso, listo_para_verificar, verificado, fusionado, bloqueado]
wps:
  A3: {agente: AG-NET, estado: en_curso, rama: wp/A3-ag-net, commit: null, evidencia: null}
  A4: {agente: AG-CTL, estado: pendiente, rama: null, commit: null, evidencia: null}
```

### Informe de entrega (`reports/<id>.md`)

- Tarea y commit.
- Qué cambió, en dos o tres líneas.
- Comandos ejecutados y su resultado.
- Hechos externos comprobados, con la salida que los respalda.
- Desviaciones respecto al contrato o a la tarjeta, si las hay.
- Deuda o pendientes que otro agente debe saber.

## Riesgos de ejecutar con agentes

| Riesgo | Cómo se manifiesta | Mitigación |
| --- | --- | --- |
| Declarar éxito sin evidencia | Un informe dice "listo" y el comando no se ejecutó o falló | VER repite la verificación; sin `evidence/` no hay paso a "verificado" |
| Pruebas manipuladas | El agente baja un umbral o desactiva una prueba para pasar | `verify/` pertenece a VER; revisión del diff y defectos introducidos a propósito por muestreo |
| Deriva de contratos | Dos agentes asumen formatos distintos | Pruebas de contrato en CI; cambios solo por `contracts/CHANGES/` y aprobados por ORQ |
| Rutas o APIs inventadas | El agente afirma que os-ken o los medidores de OVS funcionan sin probarlo | Todo hecho externo se cierra en `docs/verified-facts.md` con la salida del comando |
| Competencia por el host | Dos agentes levantan la topología a la vez y chocan puertos o subredes | `make lease` y prefijos por agente |
| Conflictos de fusión | Dos agentes editan el mismo fichero | Propiedad por directorio, ramas por tarea y fusión solo por ORQ |
| Bucles sin avance | Un agente reintenta el mismo arreglo sin cambiar de enfoque | Límites de intentos y de horas; informe de bloqueo y reasignación |
| Contexto largo o perdido | Un agente nuevo no sabe qué se decidió | Tarjeta autocontenida, `PLAN.yml` y contratos como única fuente; informe de entrega obligatorio |
| Salida de la contención | Un ataque o malware llega fuera del laboratorio | `make verify-egress`, guarda del ejecutor, `make panic` y V2 |
| Resultados que no se reproducen | Cifras que cambian al reejecutar | Semillas fijas, cuadernos ejecutados por script, auditoría V1 desde un clon limpio |
| Cifras de la literatura tomadas como ciertas | Se usan exactitudes de artículos como línea base | Se reproducen antes de citarlas; el artículo las declara como hipótesis |
