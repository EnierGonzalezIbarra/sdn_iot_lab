#!/usr/bin/env python3
"""Genera articulo_v0.docx (OOXML minimo valido) con zipfile y stdlib."""
import os
import zipfile
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(ROOT, "paper", "articulo_v0.docx")

PARRAFOS = [
    ("Title", "Borrador v0: laboratorio SDN para seguridad IoT"),
    ("Subtitle", "BORRADOR: cifras pendientes de corrida real"),
    ("Normal", "Estado: compuertas humanas asumidas, no ejecutadas. No se afirma "
               "verificación en hardware; la revisión final y la aprobación del "
               "artículo están pendientes."),
    ("Heading1", "Resumen"),
    ("Normal", "Se describe un laboratorio de seguridad para IoT construido con "
               "conmutación virtual en el host, namespaces de red y servicios en "
               "contenedores. El borrador no presenta resultados cuantitativos: "
               "todas las cifras están pendientes de corrida real en el host "
               "dedicado."),
    ("Heading1", "Metodología"),
    ("Normal", "Los planes experimentales se redactan antes de medir y se "
               "congelan mediante su hash. Cada condición se repite diez veces "
               "desde un estado limpio, con arrendamiento exclusivo del "
               "laboratorio, orden aleatorizado con semilla fija, calentamiento "
               "conservado y repeticiones fallidas visibles. Las muestras crudas "
               "y una fila por métrica se guardan en formato largo; el resumen "
               "con mediana, dispersión e intervalo por bootstrap lo genera un "
               "script. El análisis declarado es no paramétrico, con corrección "
               "por comparaciones múltiples y tamaño del efecto, e informa también "
               "los resultados negativos."),
    ("Heading1", "Laboratorio"),
    ("Normal", "El plano de datos usa Open vSwitch en el host con puente en modo "
               "de fallo seguro, de modo que las reglas instaladas sobreviven a "
               "la caída del controlador. Los dispositivos son namespaces sin "
               "ruta por defecto. El controlador hace reenvío, microsegmentación "
               "según el inventario, rechazo de ARP suplantado, mitigación por "
               "API y estadísticas; Suricata lee un puerto espejo y el sensor "
               "correlaciona alertas y aplica políticas de respuesta. El catálogo "
               "de ataques valida objetivo y tasa y registra la verdad de terreno "
               "de cada ejecución. La contención se comprueba con la prueba de "
               "salida y con el interruptor general."),
    ("Heading1", "Limitaciones"),
    ("Normal", "La evidencia disponible hasta ahora es de demostración, con "
               "ventanas reescaladas, datos sintéticos y perfiles limitados: no "
               "es publicable. La descarga de las capturas reales depende de la "
               "aprobación de licencias y no se ha realizado. No se han ejecutado "
               "comandos de laboratorio, contenedores o redes, y las auditorías "
               "de reproducción y seguridad están pendientes. Por ello este "
               "artículo no contiene cifras y se entrega como borrador."),
]

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def cuerpo():
    bloques = []
    for estilo, texto in PARRAFOS:
        pr = '<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % estilo if estilo != "Normal" else ""
        bloques.append('<w:p>%s<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>'
                       % (pr, escape(texto)))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="%s"><w:body>%s'
            '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
            '</w:body></w:document>' % (W, "".join(bloques)))


ESTILOS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:styles xmlns:w="%s">'
           '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
           '<w:name w:val="Normal"/></w:style>'
           '<w:style w:type="paragraph" w:styleId="Title">'
           '<w:name w:val="Title"/><w:basedOn w:val="Normal"/></w:style>'
           '<w:style w:type="paragraph" w:styleId="Subtitle">'
           '<w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/></w:style>'
           '<w:style w:type="paragraph" w:styleId="Heading1">'
           '<w:name w:val="heading 1"/><w:basedOn w:val="Normal"/></w:style>'
           '</w:styles>' % W)

CONTENIDOS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
              '</Types>')

RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '</Relationships>')

DOC_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '</Relationships>')

CORE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:title>Borrador v0: laboratorio SDN para seguridad IoT</dc:title>'
        '<dc:description>BORRADOR: cifras pendientes de corrida real</dc:description>'
        '</cp:coreProperties>')

ARCHIVOS = {
    "[Content_Types].xml": CONTENIDOS,
    "_rels/.rels": RELS,
    "word/document.xml": cuerpo(),
    "word/styles.xml": ESTILOS,
    "word/_rels/document.xml.rels": DOC_RELS,
    "docProps/core.xml": CORE,
}


def main():
    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
        for ruta, datos in ARCHIVOS.items():
            z.writestr(ruta, datos)
    print("generado", os.path.relpath(SALIDA, ROOT))


if __name__ == "__main__":
    main()
