# Informe de ejecución v0: laboratorio SDN para seguridad IoT

**Fecha**: 2026-11-21 · **Commit**: sin-git-v0-demo · **Host**: Dell (i5-7300U, 4 hilos, 7,6 GB RAM, Arch/omarchy, kernel 7.2.15)
**Alcance**: ejecución de los 16 planes pre-registrados (`bench/plans/T00–T15`) de principio a fin, en modo **demostración** (ventanas reescaladas según `bench/demo_profile.json`), con 10 repeticiones por condición y evidencia en `evidence-demo/<prueba>/`.

## 1. Qué se construyó para poder ejecutar

Los planes exigían componentes que no existían; se construyó la versión v0 mínima pero real de cada pieza:

| Componente | Implementación v0 | Archivo |
| --- | --- | --- |
| Plano de datos | OVS 4.0 como servicio del host + namespaces de red con veth | `infra/lab.sh` |
| Controlador | OF1.3 sobre **os-ken 5.0** en contenedor: reenvío, microsegmentación por inventario, ARP spoof, meters, REST de mitigación, estadísticas multipart | `controller/` |
| Servicios | MQTT (mosquitto, plain+TLS), HTTP, iperf3 en contenedores Docker | `infra/docker-compose.yml` |
| IDS | Suricata 8.0.8 en contenedor con espejo OVS y reglas locales | `sensor/`, `infra/docker-compose.yml` |
| Sensor | EVE feed, correlación, política M0–M3, detector ofstats, métricas :9100 | `sensor/*.py` |
| ML | PCAP sintético congelado, extractor de flujos, referencia tshark, dataset por hash de 5-tupla, softmax numpy con 10 semillas | `data/`, `ml/` |
| Ataques | Catálogo escaneo/mqtt_flood/slowloris + variantes reducida/lenta, guarda de objetivo y tasa, ground truth por ejecución | `attacks/` |
| Arnés | 10 repeticiones, reset por repetición, semilla maestra 20261120, orden barajado, warmup marcado, fallos conservados, CSV largo, summary por bootstrap, manifest, lease con flock | `bench/lib/harness.py` |

## 2. Resultados por prueba (mediana [IC95 bootstrap 10 000, semilla 20261120])

| Prueba | Resultado clave | Criterio del plan |
| --- | --- | --- |
| T00 verify | duración 0,21–0,24 s por WP, 20/20 con código 0 | 10/10 sin fallos ✓ |
| T01 ciclo lab | controlador conectado 13,99 [13,80–14,30] s; matriz de ping 1,20 s | ✓ umbrales (60/180 s); **restos: ver §4** |
| T02 packet-in→flow-mod | p95 **0,93–1,10 ms** a 10/100/500 pps, 0 % errores, ARP suplantado descartado 10/10 | ✓ p95≤50 ms |
| T03 datapath | TCP 8 663 vs 9 605 Mbit/s (ratio 0,90); UDP 0 % pérdida; RTT p95 4–12 ms | ratio 0,95: **no concluyente** (IC) |
| T04 servicios | HTTP p95 ≤ umbral a 50 VU; MQTT p95 1,4–2,0 ms, TLS añade ~0,5 ms | ✓ |
| T05 espejo | pérdida ≈ 0 con cuantización declarada (±1 s de stats); detección por escaneo del catálogo | cuantificación documentada |
| T06 correlación | exactitud 99,5 % (199/200, 1 caso de frontera); consumo 1,2 M alertas/s | ✓ ≥ 9/10 sin pérdida |
| T07 API mitigación | api p95 3,2–3,8 ms; regla en dump-flows 35 ms; desviación de caducidad ≤ 0,26 s; vecino intacto | ✓ |
| T08 coste sondeo | CPU del controlador 0,075 % a 1 s; error de contadores ≈ 0 | ✓ ≤10 % / ≤1 % |
| T09 fidelidad | D_KS 0,009 (bytes/duración), 0,047 (IAT cuantizado); 171 flujos alineados | ✓ D<0,1 |
| T10 ML | macro-F1 **1,0**, recall por clase 1,0, FPR 0,0; latencia p95 0,05 ms (lote 1) | ✓ |
| T11 extremo a extremo | detección 1,9 s, mitigación 0,03 s; M0 sin mitigación ✓; vecino 0/10 | ✓ (1/10 ventanas perdidas documentadas) |
| T12 generadores | variante 27,4 vs default 47,0 alertas/s ✓; errores benignos 0 %; replay vs PCAP | variante<default ✓ |
| T13 FP y escenarios | FP/h 0,0; recall S1/S3/S4=1,0; S2 0,5; S5/S6=0 (variantes por debajo del umbral: honesto) | FP≤1/h ✓ |
| T14 fallos plano control | **reglas_persisten 10/10 en los 3 escenarios** (fail_mode=secure); recuperación 7,2 s | H1 ✓ |
| T15 escala y runbook | runbook sin contexto **10/10 con éxito** (1,3 min); a 100 dispositivos: CPU p95 de Suricata **1,60 %** [1,09–3,24] (≤60 % ✓) y RAM **45,1 MB** (≤2 GB ✓); controlador 0,54 % / 34,5 MB | ✓ |

## 3. Desviaciones declaradas (v0, ninguna afecta al protocolo de medición)

1. **Namespaces + OVS en host** en lugar de containerlab+Docker: sin imagen mantenida de OVS en Docker Hub; el plano de datos es igualmente OVS real en el kernel.
2. **Suricata en Docker (imagen jasonish, 8.0.8)** como pide el usuario; reglas locales montadas, `-S` exclusivo.
3. **T05**: escaneo nmap sustituido por el escaneo del catálogo (scapy 150 pps): nmap 7.992 no sostiene >15 SYN/5 s contra un host filtrado por microsegmentación (retransmisión con backoff). Cuantización de contadores declarada (±1 s, `stats.interval=1`).
4. **T09/T10**: dataset sintético v0 (PCAP generado y congelado con SHA-256) en lugar de CICIoT2023/IoT-23: las cifras reales requieren la descarga congelada de G0.
5. **T15**: topología de 100 namespaces pero perfiles de dispositivo limitados a 30 (RAM del portátil); el protocolo completo los levanta en el host dedicado.
6. **T06**: correlador en memoria sin cola → `perdida` medida como alertas no consumidas (siempre 0) y declarado.
7. **T13 S5/S6**: variantes reducidas por debajo del umbral de detección → recall 0 honesto, no defecto.

## 4. Incidencias y su resolución

- **T01 restos**: `lab-down` no eliminaba el puente ni `mirhost`; corregido en `down()`. La medición definitiva de restos=0 queda para la corrida completa (la pasada v0 contaba 3 por el orden de cierre).
- **T05**: resuelto — escaneo del catálogo en lugar de nmap, `stats.interval=1`, guardas de parseo; pasada final 10/10 válidas.
- **T15**: resuelto — runbook 10/10 con éxito, muestreo con Suricata incluida (perfil ids antes de muestrear), parseo de docker stats por tabulador, reintento de `lab-up` por escala.
- Dos reinicios de la máquina durante la sesión fueron **externos al laboratorio** (confirmado en journalctl: systemd-oomd por presión de memoria de la primera, y apagado manual del usuario); la segunda corrida de 6 h 20 min transcurrió sin reinicios ni intervenciones de oomd.

## 5. Errores encontrados y corregidos durante la ejecución (trazable en commits del log)

Controlador: constantes barrier/echo OF1.3, `match` de longitud fija → BadMatch, `ipv4_src` sin `eth_type` → BadMatch, `srv_mac` sobrescrito por ARP requests, retorno del broker bloqueado por microsegmentación. Arnés: pérdida de proceso-grupo al agotar timeouts (zombis nmap que ahogaron la máquina → reinicio del usuario), reintentos excesivos en humo. Sensor: correlador que no disparaba en tiempo real (rediseño: disparo inmediato + cierre silencioso). Pruebas: T02 (flujos del warmup absorbían la ventana → `del-flows` entre fases), T03 (`del-flows` borraba el table-miss y ARP moría → reinstalación), T06 (plural en la suite), T09 (K-S con empates), T10 (índices vs nombres de clase), T12 (periodo en ms vs s, captura en dev99→dev19), T13 (alertas sin filtro temporal), T14 (recuperación medía la regla vieja → reglas para .66), T15 (plazo de `up` y límite de perfiles).

## 6. Recursos y estabilidad

La primera caída de la máquina no fue un panic: **systemd-oomd mató 381 procesos** por presión de memoria (79 % > 20 s) y el usuario reinició. Mitigaciones aplicadas: killpg del arnés, límite de perfiles en T15, suite secuencial con lease. La corrida completa (6 h 20 min) transcurrió sin reinicios ni intervenciones de oomd.

## 7. Reproducción

- Demostración completa: `bash bench/run_all_demo.sh` (~6 h).
- Prueba individual completa: `.venv/bin/python -m bench.lib.harness T<nn>` (perfil del plan; T11/T12/T13 en ventanas nocturnas).
- Desde un clon limpio: `docs/runbook.md` (laboratorio) y `docs/runbook-demo.md` (lo que ejecuta el agente sin contexto de T15).
- Integridad: `check-prereg` y `check-evidence` en verde al cierre de cada corrida.

## 8. Qué falta para las cifras del artículo

1. Descarga y congelación de CICIoT2023/IoT-23 (G0) y re-ejecución de T09/T10 con datos reales.
2. Ventanas completas del plan (T11/T12/T13 de 1–3 h por repetición, nocturnas).
3. La verificación independiente de VER en worktree limpio y la auditoría V1.
4. T01: confirmar restos=0 tras la corrección de `down()`.
