# Artículo (borrador)

Contenido:

| Archivo | Qué es |
| --- | --- |
| `metodologia.md` | Borrador de metodología y descripción del laboratorio (C9a). |
| `articulo_v0.docx` | Artículo Word mínimo y válido, generado por `make_docx.py` con `zipfile` y OOXML estándar. |
| `make_docx.py` | Generador del `.docx`; se puede volver a ejecutar en cualquier clon. |
| `refs.bib` | Solo referencias verificables: documentos locales e identificadores estándar exactos. |
| `numbers.json` | Manifiesto vacío: ninguna cifra de resultado está publicada todavía. |
| `check_numbers.py` | Traza cada cifra del texto al cuaderno o CSV que la produjo. |

## Comprobación de cifras

```bash
python3 paper/check_numbers.py
```

Escanea los archivos Markdown y Word del directorio. Ignora código entre
comillas invertidas o bloques, identificadores de tarea/compuerta/versión,
años y direcciones; cuenta las cifras de resultado en prosa. Cada token debe
aparecer como clave de `numbers.json`, cuyo valor es la ruta de origen
(`notebooks/<nombre>.csv` o `evidence/<prueba>/summary.csv`). Con el manifest
vacío y el borrador sin cifras, la comprobación sale en verde; en cuanto se
escriba una mediana real hay que añadir su origen.

Para construir un manifest de prueba a partir de la evidencia de demostración:

```bash
python3 paper/check_numbers.py --from-evidence
```

Eso rellena `numbers.json` desde `evidence-demo/*/summary.csv`. Es solo para
probar el mecanismo: esas cifras son **demo, no publicables** y no deben
trasladarse al artículo. Para recuperar el manifest vacío, vuelve a escribir
`{}` en `paper/numbers.json`.

## Generación del Word

```bash
python3 paper/make_docx.py
unzip -t paper/articulo_v0.docx
```

El documento lleva el aviso explícito «BORRADOR: cifras pendientes de corrida
real». No incluye cifras de resultado, no afirma ejecución en hardware y no da
por aprobadas las compuertas de revisión y aprobación: están **asumidas, no
ejecutadas**.
