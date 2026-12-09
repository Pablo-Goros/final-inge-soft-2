"""Exporta a PNG los diagramas Mermaid de tp/recursos con el tema común.

Cada bloque ```mermaid que deba exportarse empieza con una línea
``%% salida: nombre.png``. El script genera ese archivo en tp/recursos con
tema-mermaid.json, escala 2 y fondo blanco, para que todas las figuras del
informe compartan herramienta y estilo. Los bloques sin esa línea se omiten.

Uso:
    python3 herramientas/renderizar_diagramas.py [archivo.md ...]

Sin argumentos procesa todos los .md de tp/recursos. Usa ``mmdc`` si la
variable MMDC indica su ruta o si está en el PATH. Si no, recurre a
``npx -y @mermaid-js/mermaid-cli``. PUPPETEER_CONFIG puede indicar un JSON de
configuración de Puppeteer, por ejemplo para usar el Chrome instalado.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RECURSOS = RAIZ / "tp" / "recursos"
TEMA = RECURSOS / "tema-mermaid.json"
PATRON_BLOQUE = re.compile(r"^```mermaid\n(.*?)^```", re.MULTILINE | re.DOTALL)
PATRON_SALIDA = re.compile(r"^\s*%%\s*salida:\s*([a-z0-9-]+\.png)\s*$")


def comando_mermaid() -> list[str]:
    ruta = os.environ.get("MMDC") or shutil.which("mmdc")
    if ruta:
        return [ruta]
    return ["npx", "-y", "@mermaid-js/mermaid-cli"]


def bloques_con_salida(archivo: Path) -> list[tuple[str, str]]:
    texto = archivo.read_text(encoding="utf-8")
    resultado = []
    for bloque in PATRON_BLOQUE.findall(texto):
        lineas = bloque.splitlines()
        primera = next((linea for linea in lineas if linea.strip()), "")
        coincidencia = PATRON_SALIDA.match(primera)
        if coincidencia:
            resultado.append((coincidencia.group(1), bloque))
    return resultado


def exportar(nombre: str, fuente: str, base: list[str]) -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        entrada = Path(carpeta) / "diagrama.mmd"
        entrada.write_text(fuente, encoding="utf-8")
        comando = base + [
            "-i", str(entrada),
            "-o", str(RECURSOS / nombre),
            "-c", str(TEMA),
            "-s", "2",
            "-b", "white",
        ]
        configuracion = os.environ.get("PUPPETEER_CONFIG")
        if configuracion:
            comando += ["-p", configuracion]
        subprocess.run(comando, check=True, stdout=subprocess.DEVNULL)
    print(f"Exportado {nombre}")


def main(argumentos: list[str]) -> int:
    archivos = [Path(a).resolve() for a in argumentos] or sorted(RECURSOS.glob("*.md"))
    base = comando_mermaid()
    total = 0
    for archivo in archivos:
        for nombre, fuente in bloques_con_salida(archivo):
            exportar(nombre, fuente, base)
            total += 1
    print(f"Diagramas exportados: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
