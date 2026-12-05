#!/usr/bin/env python3
"""Extrae contenido de DOCX y PPTX a Markdown para facilitar la búsqueda."""

from __future__ import annotations

import argparse
from collections.abc import Iterable
from pathlib import Path
import re
import sys


EXTENSIONES_ADMITIDAS = {".docx", ".pptx"}
AVISO_VISUAL = (
    "[Se detectó contenido visual o incompatible. Consultá el original para ver "
    "imágenes, gráficos, diagramas, ecuaciones, multimedia o la disposición visual.]"
)
AVISO_SIN_TEXTO = (
    "[No se pudo extraer texto. Consultá el original para ver el contenido visual o incompatible.]"
)


def leer_argumentos() -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        description="Extrae contenido de DOCX o PPTX a Markdown."
    )
    analizador.add_argument("entrada", type=Path, help="Archivo DOCX o PPTX de entrada")
    analizador.add_argument(
        "--salida", "--output", required=True, type=Path, help="Ruta de salida del Markdown en UTF-8"
    )
    return analizador.parse_args()


def normalizar_texto(text: str) -> str:
    """Normaliza los saltos de línea y los espacios al final sin interpretar el texto."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def celda_markdown(text: str) -> str:
    """Escapa el texto de una celda de tabla Markdown."""
    return (
        normalizar_texto(text)
        .replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\n", "<br>")
    )


def tabla_markdown(rows: Iterable[Iterable[str]]) -> list[str]:
    matrix = [[celda_markdown(cell) for cell in row] for row in rows]
    if not matrix:
        return []
    width = max(len(row) for row in matrix)
    if width == 0:
        return []
    normalized = [row + [""] * (width - len(row)) for row in matrix]
    salida = [
        "| " + " | ".join(normalized[0]) + " |",
        "| " + " | ".join(["---"] * width) + " |",
    ]
    salida.extend("| " + " | ".join(row) + " |" for row in normalized[1:])
    return salida


def extraer_docx(ruta_entrada: Path) -> tuple[list[str], int]:
    try:
        from docx import Document
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:
        raise RuntimeError(
            "falta la dependencia 'python-docx'. Ejecutá "
            "'python -m pip install -r dependencias.txt'"
        ) from exc

    try:
        document = Document(ruta_entrada)
        bloques: list[str] = []
        bloques_extraidos = 0
        for block in document.iter_inner_content():
            if isinstance(block, Paragraph):
                text = normalizar_texto(block.text)
                if not text:
                    continue
                nombre_estilo = block.style.name if block.style is not None else ""
                encabezado = re.fullmatch(r"Heading ([1-9])", nombre_estilo)
                if encabezado:
                    level = min(int(encabezado.group(1)) + 1, 6)
                    bloques.extend([f"{'#' * level} {text}", ""])
                else:
                    bloques.extend([text, ""])
                bloques_extraidos += 1
            elif isinstance(block, Table):
                table = tabla_markdown(
                    ([cell.text for cell in row.cells] for row in block.rows)
                )
                if table:
                    bloques.extend(table + [""])
                    bloques_extraidos += 1

        advertencias = 0
        elementos_visuales = {"drawing", "object", "oMath", "oMathPara", "pict"}
        tiene_contenido_visual = any(
            element.tag.rsplit("}", 1)[-1] in elementos_visuales
            for element in document.element.iter()
        )
        if tiene_contenido_visual:
            bloques.extend([AVISO_VISUAL, ""])
            advertencias += 1
        if bloques_extraidos == 0:
            bloques.extend([AVISO_SIN_TEXTO, ""])
            advertencias += 1
        return bloques, advertencias
    except Exception as exc:
        raise RuntimeError(f"no se pudo extraer el DOCX: {exc}") from exc


def _contenido_forma_pptx(shape: object) -> tuple[list[str], bool]:
    """Devuelve el texto o la tabla en Markdown e indica si hay que consultar el original."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    if getattr(shape, "shape_type", None) == MSO_SHAPE_TYPE.GROUP:
        bloques: list[str] = []
        visual = False
        for child in shape.shapes:
            bloques_hijo, hijo_visual = _contenido_forma_pptx(child)
            bloques.extend(bloques_hijo)
            visual = visual or hijo_visual
        return bloques, visual

    if getattr(shape, "has_table", False):
        table = tabla_markdown(
            ([cell.text for cell in row.cells] for row in shape.table.rows)
        )
        return (table + [""] if table else []), False

    elementos_xml_visuales = {
        "audioFile",
        "blip",
        "chart",
        "graphicData",
        "oleObj",
        "videoFile",
    }
    tiene_contenido_visual = any(
        element.tag.rsplit("}", 1)[-1] in elementos_xml_visuales
        for element in shape.element.iter()
    )

    if getattr(shape, "has_text_frame", False):
        paragraphs = [
            normalizar_texto(paragraph.text)
            for paragraph in shape.text_frame.paragraphs
            if normalizar_texto(paragraph.text)
        ]
        return ([*paragraphs, ""] if paragraphs else []), tiene_contenido_visual

    tipos_visuales = {
        MSO_SHAPE_TYPE.CHART,
        MSO_SHAPE_TYPE.DIAGRAM,
        MSO_SHAPE_TYPE.EMBEDDED_OLE_OBJECT,
        MSO_SHAPE_TYPE.IGX_GRAPHIC,
        MSO_SHAPE_TYPE.INK,
        MSO_SHAPE_TYPE.LINKED_PICTURE,
        MSO_SHAPE_TYPE.LINKED_OLE_OBJECT,
        MSO_SHAPE_TYPE.MEDIA,
        MSO_SHAPE_TYPE.PICTURE,
        MSO_SHAPE_TYPE.WEB_VIDEO,
    }
    return [], tiene_contenido_visual or getattr(shape, "shape_type", None) in tipos_visuales


def extraer_pptx(ruta_entrada: Path) -> tuple[list[str], int]:
    try:
        from pptx import Presentation
    except ImportError as exc:
        raise RuntimeError(
            "falta la dependencia 'python-pptx'. Ejecutá "
            "'python -m pip install -r dependencias.txt'"
        ) from exc

    try:
        presentation = Presentation(ruta_entrada)
        bloques: list[str] = []
        advertencias = 0
        for numero_diapositiva, slide in enumerate(presentation.slides, start=1):
            bloques.extend([f"## Diapositiva {numero_diapositiva}", ""])
            bloques_diapositiva: list[str] = []
            visual = False
            for shape in slide.shapes:
                bloques_forma, forma_visual = _contenido_forma_pptx(shape)
                bloques_diapositiva.extend(bloques_forma)
                visual = visual or forma_visual

            bloques.extend(bloques_diapositiva)
            notas_extraidas = False
            if slide.has_notes_slide:
                marco_notas = slide.notes_slide.notes_text_frame
                if marco_notas is not None:
                    notes = [
                        normalizar_texto(paragraph.text)
                        for paragraph in marco_notas.paragraphs
                        if normalizar_texto(paragraph.text)
                    ]
                    if notes:
                        bloques.extend(["### Notas del presentador", "", *notes, ""])
                        notas_extraidas = True

            if visual:
                bloques.extend([AVISO_VISUAL, ""])
                advertencias += 1
            if not bloques_diapositiva and not notas_extraidas and not visual:
                bloques.extend([AVISO_SIN_TEXTO, ""])
                advertencias += 1
        if not presentation.slides:
            bloques.extend([AVISO_SIN_TEXTO, ""])
            advertencias += 1
        return bloques, advertencias
    except Exception as exc:
        raise RuntimeError(f"no se pudo extraer el PPTX: {exc}") from exc


def extraer(ruta_entrada: Path, ruta_salida: Path) -> int:
    if not ruta_entrada.is_file():
        raise ValueError(f"no existe el archivo de entrada: {ruta_entrada}")
    extension = ruta_entrada.suffix.lower()
    if extension not in EXTENSIONES_ADMITIDAS:
        supported = ", ".join(sorted(EXTENSIONES_ADMITIDAS))
        raise ValueError(f"la extensión de entrada debe ser una de: {supported}")
    if ruta_entrada.resolve() == ruta_salida.resolve():
        raise ValueError("las rutas de entrada y salida deben ser distintas")

    if extension == ".docx":
        cuerpo, advertencias = extraer_docx(ruta_entrada)
    else:
        cuerpo, advertencias = extraer_pptx(ruta_entrada)

    bloques = [f"# Extracto de fuente: {ruta_salida.stem}", "", *cuerpo]
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text(
        "\n".join(bloques).rstrip() + "\n", encoding="utf-8", newline="\n"
    )
    return advertencias


def ejecutar() -> int:
    argumentos = leer_argumentos()
    try:
        advertencias = extraer(argumentos.entrada, argumentos.salida)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Extracto de {argumentos.entrada} guardado en {argumentos.salida}.")
    if advertencias:
        print(
            f"Advertencia: revisá {advertencias} ubicación(es) en el archivo original.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(ejecutar())
