#!/usr/bin/env python3
"""Extrae texto de un PDF a Markdown y separa las páginas."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys


AVISO_VISUAL = (
    "[No se pudo extraer texto. Consultá la página original para ver el contenido visual o escaneado.]"
)
AVISO_POCO_TEXTO = (
    "[Se extrajo poco texto. Consultá la página original para ver el contenido visual.]"
)


def leer_argumentos() -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        description="Extrae texto de PDF y conserva los números de página."
    )
    analizador.add_argument("entrada", type=Path, help="Archivo PDF de entrada")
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


def extraer(ruta_entrada: Path, ruta_salida: Path) -> int:
    if not ruta_entrada.is_file():
        raise ValueError(f"no existe el PDF de entrada: {ruta_entrada}")
    if ruta_entrada.suffix.lower() != ".pdf":
        raise ValueError(f"la entrada debe ser un archivo .pdf: {ruta_entrada}")
    if ruta_entrada.resolve() == ruta_salida.resolve():
        raise ValueError("las rutas de entrada y salida deben ser distintas")

    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError(
            "falta la dependencia 'pypdf'. Ejecutá "
            "'python -m pip install -r dependencias.txt'"
        ) from exc

    try:
        reader = PdfReader(ruta_entrada)
        if reader.is_encrypted:
            try:
                desbloqueado = reader.decrypt("")
            except Exception as exc:  # pypdf puede arrojar errores propios del lector
                raise ValueError("el PDF está cifrado y no se pudo leer") from exc
            if not desbloqueado:
                raise ValueError("el PDF está cifrado y requiere una contraseña")

        bloques = [f"# Extracto de fuente: {ruta_salida.stem}", ""]
        paginas_con_poco_texto = 0
        for numero_pagina, page in enumerate(reader.pages, start=1):
            text = normalizar_texto(page.extract_text() or "")
            bloques.extend([f"## Página {numero_pagina}", ""])
            caracteres_visibles = len(re.sub(r"\s", "", text))
            if not text:
                bloques.extend([AVISO_VISUAL, ""])
                paginas_con_poco_texto += 1
            else:
                bloques.extend([text, ""])
                if caracteres_visibles < 20:
                    bloques.extend([AVISO_POCO_TEXTO, ""])
                    paginas_con_poco_texto += 1
    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError(f"no se pudo extraer el PDF: {exc}") from exc

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text("\n".join(bloques).rstrip() + "\n", encoding="utf-8", newline="\n")
    return paginas_con_poco_texto


def ejecutar() -> int:
    argumentos = leer_argumentos()
    try:
        paginas_con_poco_texto = extraer(argumentos.entrada, argumentos.salida)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Extracto de {argumentos.entrada} guardado en {argumentos.salida}.")
    if paginas_con_poco_texto:
        print(
            f"Advertencia: revisá {paginas_con_poco_texto} página(s) en el PDF original.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(ejecutar())
