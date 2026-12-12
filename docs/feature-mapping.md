# Mapeo de características v0 (extractor ↔ referencia)

**Estado: demo, no publicable.** Definiciones tomadas directamente de la fuente
v0: `data/features.py` (extractor de flujos) y `data/reference_tshark.py`
(referencia con tshark). Las cifras de fidelidad que comparan ambos extractores
viven en `evidence-demo/T09/summary.csv` y se clasifican en
`reports/feature_validation.md`.

## Definición de flujo

Un flujo es la 5-tupla `(src_ip, dst_ip, proto, sport, dport)`:

- extractor: `data/features.py:22` — clave `(ip.src, ip.dst, proto, sport, dport)`;
  solo se procesan paquetes con `IP` y `TCP` o `UDP` (`data/features.py:18`).
- referencia: `data/reference_tshark.py:27` — misma clave a partir de los campos
  tshark `ip.src`, `ip.dst`, `ip.proto`, `tcp.srcport`/`udp.srcport`,
  `tcp.dstport`/`udp.dstport` (`data/reference_tshark.py:8-16, 22-27`).

`proto` es el número de protocolo IP: 6 = TCP, 17 = UDP (`data/features.py:21`).

## Campos por flujo

Ambos extractores emiten las mismas 10 columnas (`data/features.py:56-57`,
`data/reference_tshark.py:52-53`):

| Campo | Definición | Extractor (`data/features.py`) | Referencia (`data/reference_tshark.py`) |
| --- | --- | --- | --- |
| `src_ip`, `dst_ip` | IP origen/destino del flujo | `:22` | `:22` |
| `proto` | 6 (TCP) / 17 (UDP) | `:21` | `:22` |
| `sport`, `dport` | Puerto origen/destino | `:22` | `:23-24` |
| `duracion_s` | `max(ts) - min(ts)` de los paquetes del flujo; 0.0 si hay un solo paquete; redondeado a 6 decimales | `:47` | `:38` |
| `bytes` | Suma de `len(pkt)` (longitud del paquete captura) | `:29` | `:30` (`frame.len`) |
| `paquetes` | Número de paquetes del flujo | `:30` | `:31` |
| `iat_medio_ms` | Media de los intervalos entre paquetes consecutivos, en ms; 0.0 si no hay intervalos | `:36-42` | `:35, 40` |
| `syn_rate` | Paquetes con flag SYN / total de paquetes; redondeado a 4 decimales | `:31-32, 50` | `:26, 41` |

## Diferencia declarada entre extractor y referencia

- El extractor v0 acepta `--iat-quant-ms` (`data/features.py:68`) y cuantiza el
  IAT medio a múltiplos de ese paso (`data/features.py:39-40`). La referencia
  tshark **no** cuantiza (`data/reference_tshark.py:40`). Es la "aproximación
  declarada" del extractor v0, análoga a la cuantización de NFStream
  (`data/features.py:4-7`).
- El flag SYN se lee con scapy (`int(l4.flags) & 0x02`, `data/features.py:31`)
  frente al campo tshark `tcp.flags.syn` (`data/reference_tshark.py:10, 26`).
- La referencia invoca `tshark -r <pcap> -T fields -E separator=,` con los campos
  de `data/reference_tshark.py:8-16`; requiere tshark instalado (no hay
  sustituto en el venv).

## Trazabilidad

- Dataset etiquetado derivado: `data/lab_v0/dataset.csv` (171 flujos, fixture
  sintético congelado; ver `data/README.md` y `docs/labeling.md`).
- Comparación K-S extractor vs referencia: `bench/tests/T09.py`, plan
  `bench/plans/T09.yml`, cifras demo en `evidence-demo/T09/summary.csv`.
