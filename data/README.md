# Datos del laboratorio

**Estado: demo, no publicable.** Las compuertas G0–G5 están **asumidas, no
ejecutadas**. Este directorio contiene el fixture sintético congelado de la v0 y
el registro de las descargas de datasets externos (pendientes de G0).

## Fixture sintético congelado v0

| Artefacto | Qué es |
| --- | --- |
| `lab_v0.pcap` | PCAP sintético generado por `gen_pcap.py` (tráfico benigno + ataques del catálogo contra `10.20.0.66`) |
| `lab_v0.pcap.sha256` | Hash SHA-256 congelado del PCAP anterior |
| `lab_v0/features_ext.csv` | Flujos extraídos con `features.py` (extractor v0) |
| `lab_v0/features_ref.csv` | Flujos de referencia calculados con `reference_tshark.py` (tshark) |
| `lab_v0/dataset.csv` | Dataset etiquetado (`dataset.py`): 171 flujos, particiones `c01`–`c10` por hash de 5-tupla |

SHA-256 del PCAP congelado (citado literalmente de `lab_v0.pcap.sha256`):

```
9664be52b8f76b66239e311bc305fdce03ecd8cdb01fb58dd28566650fc2c742  lab_v0.pcap
```

Definiciones de campo: `docs/feature-mapping.md`. Etiquetado y partición:
`docs/labeling.md`. Ficha del dataset: `DATASHEET.md` (raíz del repo).
Composición y cifras: solo desde estos CSV; nunca a mano.

## Datasets externos (pendientes de G0)

### CICIoT2023 — NO descargado

- Requiere **registro personal** en la web de la University of New Brunswick
  (<https://www.unb.ca/cic/research/datasets/ciot2023.html>) y aceptación de su
  licencia; la descarga no es anónima ni automatizable.
- **Estado: detenido por instrucción del usuario.** No se ha descargado nada ni
  se ha aceptado ninguna licencia.

### IoT-23 — descarga oficial completada (2026-12-12)

- Licencia: **CC BY 4.0** (Centro CTU / Stratosphere Lab,
  <https://www.stratosphereips.org/datasets-iot23>); también publicado en Zenodo
  (doi:10.5281/zenodo.4743746, acceso abierto).
- Tarball oficial **"small"** de CTU descargado el 2026-12-12 desde
  `https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/iot_23_datasets_small.tar.gz`
  a `iot23/iot_23_datasets_small.tar.gz`.
- **Descarga completada y verificada localmente:**
  - Tamaño: **9 373 916 249 bytes** (~8,7 GiB).
  - SHA-256: `44ee6b64cd311d116a06d0e22838bf39018bfc631b5d9cd7ba1b53df5800e3e0`
    (registrado en `iot23/iot_23_datasets_small.tar.gz.sha256`, versionado).
- El hash certifica la integridad del archivo descargado en esta máquina; la
  congelación para entrenamiento/evidencia queda sujeta a G0 (licencias) y a la
  extracción/conversión en el host dedicado. **El tarball no se versiona**
  (`.gitignore`); sí se versiona su checksum.

- Hasta que G0 confirme licencias y el hash quede congelado, **ningún dato de
  estos datasets se usa en entrenamiento ni en evidencia**.

## Reglas

- Los fixtures congelados (`lab_v0*`) no se modifican; cualquier cambio pasa por
  `bench/plans/CHANGES/` y se registra en `DATASHEET.md`.
- `data/iot23/`: descarga completada y checksum versionado; no forma parte del
  árbol publicable hasta su congelación en el host (G0 + extracción).
- Ver `reports/pending-external-machine.md` §5 (datos, malware y artículo).
