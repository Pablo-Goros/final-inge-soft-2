#!/usr/bin/env python3
"""Verifica la estructura del repositorio del trabajo final."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
import sys
from urllib.parse import unquote

try:
    import yaml
except ImportError:
    print(
        "ERROR de dependencias. Falta PyYAML. Ejecutá "
        "'python -m pip install -r dependencias.txt'",
        file=sys.stderr,
    )
    raise SystemExit(2)


RAIZ = Path(__file__).resolve().parents[1]
TEMAS = RAIZ / "wiki" / "temas"
CATALOGO = RAIZ / "fuentes" / "catalogo.yaml"
INDICE = RAIZ / "wiki" / "indice.md"

RUTAS_REQUERIDAS = (
    "AGENTS.md",
    "materia.yaml",
    "README.md",
    "fuentes/teoria-pendiente",
    "fuentes/teoria-procesada/originales",
    "fuentes/teoria-procesada/extractos",
    "fuentes/practica-pendiente",
    "fuentes/practica-procesada/originales",
    "fuentes/practica-procesada/extractos",
    "fuentes/catalogo.yaml",
    "wiki/indice.md",
    "wiki/README.md",
    "wiki/plantilla-tema.md",
    "wiki/temas",
    ".agents/skills/incorporar-material/SKILL.md",
    "tp/AGENTS.md",
    "tp/indice.md",
    "tp/consigna.md",
    "tp/latex/informe.tex",
    "tp/decisiones",
    "tp/recursos",
    "herramientas/extraer_office.py",
    "herramientas/extraer_pdf.py",
    "herramientas/validar_repo.py",
)
CAMPOS_TEMA = ("titulo", "alias", "fuentes", "relacionados", "prerrequisitos")
CAMPOS_LISTA = ("alias", "fuentes", "relacionados", "prerrequisitos")
PATRON_IDENTIFICADOR = r"[a-z0-9]+(?:-[a-z0-9]+)*"
PATRON_ARCHIVO_TEMA = re.compile(PATRON_IDENTIFICADOR + r"\.md")
TIPOS_FUENTE = {
    "oficial": ("OFF", "teoria-procesada"),
    "externa": ("EXT", "teoria-procesada"),
    "practica": ("PR", "practica-procesada"),
}
PREFIJOS_FUENTE = "|".join(prefix for prefix, _ in TIPOS_FUENTE.values())
FORMATO_ID_FUENTE = rf"(?:{PREFIJOS_FUENTE})-\d{{3,}}"
PATRON_ID_FUENTE = re.compile(FORMATO_ID_FUENTE)
PATRON_CITA_FUENTE = re.compile(r"\b" + FORMATO_ID_FUENTE + r"\b")
CLASES_PRACTICA = ("consigna", "informe", "devolucion", "otro")
PATRON_ENLACE_MARKDOWN = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


@dataclass
class Validacion:
    errores: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    def error(self, ubicacion: str, mensaje: str) -> None:
        self.errores.append(f"ERROR {ubicacion}: {mensaje}")

    def advertencia(self, ubicacion: str, mensaje: str) -> None:
        self.advertencias.append(f"ADVERTENCIA {ubicacion}: {mensaje}")


def ruta_visible(path: Path) -> str:
    try:
        return path.relative_to(RAIZ).as_posix()
    except ValueError:
        return str(path)


def leer_yaml(path: Path, validacion: Validacion) -> object | None:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        validacion.error(ruta_visible(path), f"debe estar en UTF-8 ({exc})")
    except yaml.YAMLError as exc:
        validacion.error(ruta_visible(path), f"YAML mal formado ({exc})")
    except OSError as exc:
        validacion.error(ruta_visible(path), f"no se pudo leer ({exc})")
    return None


def leer_metadatos(path: Path, validacion: Validacion) -> tuple[dict, str] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        validacion.error(ruta_visible(path), f"no se pudo leer como UTF-8 ({exc})")
        return None

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        validacion.error(ruta_visible(path), "faltan los guiones de apertura de los metadatos '---'")
        return None
    try:
        closing = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        validacion.error(ruta_visible(path), "faltan los guiones de cierre de los metadatos '---'")
        return None

    try:
        data = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError as exc:
        validacion.error(ruta_visible(path), f"metadatos YAML mal formados ({exc})")
        return None
    if not isinstance(data, dict):
        validacion.error(ruta_visible(path), "los metadatos deben ser un mapa YAML")
        return None
    return data, "\n".join(lines[closing + 1 :])


def validar_rutas(validacion: Validacion) -> None:
    for relativa in RUTAS_REQUERIDAS:
        if not (RAIZ / relativa).exists():
            validacion.error(relativa, "falta una ruta requerida")


def resolver_ruta_fuente(relativa: str, ubicacion: str, validacion: Validacion) -> Path | None:
    candidata = (RAIZ / "fuentes" / relativa).resolve()
    raiz_fuentes = (RAIZ / "fuentes").resolve()
    if candidata != raiz_fuentes and raiz_fuentes not in candidata.parents:
        validacion.error(ubicacion, f"la ruta queda fuera de fuentes/: {relativa!r}")
        return None
    return candidata


def validar_catalogo(validacion: Validacion) -> set[str]:
    if not CATALOGO.is_file():
        return set()
    data = leer_yaml(CATALOGO, validacion)
    if data is None:
        return set()
    if not isinstance(data, dict) or set(data) != {"fuentes"}:
        validacion.error("fuentes/catalogo.yaml", "la raíz debe contener solo una lista 'fuentes'")
        return set()
    entradas = data["fuentes"]
    if not isinstance(entradas, list):
        validacion.error("fuentes/catalogo.yaml", "'fuentes' debe ser una lista")
        return set()

    ids: set[str] = set()
    for number, entrada in enumerate(entradas, start=1):
        ubicacion = f"fuentes/catalogo.yaml, entrada {number}"
        if not isinstance(entrada, dict):
            validacion.error(ubicacion, "la entrada debe ser un mapa")
            continue
        requeridos = {"id", "titulo", "tipo", "ruta"}
        faltantes = requeridos - set(entrada)
        desconocidos = set(entrada) - requeridos - {"extracto", "clase", "casos"}
        if faltantes:
            validacion.error(ubicacion, f"faltan campos: {', '.join(sorted(faltantes))}")
        if desconocidos:
            validacion.error(ubicacion, f"campos desconocidos: {', '.join(sorted(desconocidos))}")

        id_fuente = entrada.get("id")
        if not isinstance(id_fuente, str) or not PATRON_ID_FUENTE.fullmatch(id_fuente):
            validacion.error(ubicacion, "'id' debe tener el formato OFF-NNN, EXT-NNN o PR-NNN")
        elif id_fuente in ids:
            validacion.error(ubicacion, f"ID de fuente duplicado {id_fuente}")
        else:
            ids.add(id_fuente)

        titulo = entrada.get("titulo")
        if not isinstance(titulo, str) or not titulo.strip():
            validacion.error(ubicacion, "'titulo' debe ser texto no vacío")

        tipo_fuente = entrada.get("tipo")
        estructura_fuente = TIPOS_FUENTE.get(tipo_fuente) if isinstance(tipo_fuente, str) else None
        directorio_procesado = None
        if estructura_fuente is None:
            validacion.error(ubicacion, "'tipo' debe ser 'oficial', 'externa' o 'practica'")
        else:
            prefix, directorio_procesado = estructura_fuente
            if isinstance(id_fuente, str) and not id_fuente.startswith(f"{prefix}-"):
                validacion.error(ubicacion, f"el prefijo del ID no coincide con el tipo {tipo_fuente!r}")

        if tipo_fuente == "practica":
            if entrada.get("clase") not in CLASES_PRACTICA:
                validacion.error(ubicacion, "'clase' debe ser 'consigna', 'informe', 'devolucion' u 'otro'")
            if "casos" in entrada:
                casos = entrada["casos"]
                if not isinstance(casos, list) or not casos or not all(
                    isinstance(caso, str) and re.fullmatch(PATRON_IDENTIFICADOR, caso) for caso in casos
                ):
                    validacion.error(ubicacion, "'casos' debe contener identificadores en minúsculas separados por guiones")
                elif len(set(casos)) != len(casos):
                    validacion.error(ubicacion, "'casos' debe contener identificadores distintos")
        elif "clase" in entrada or "casos" in entrada:
            validacion.error(ubicacion, "'clase' y 'casos' solo se admiten para fuentes de práctica")

        original = entrada.get("ruta")
        if not isinstance(original, str) or not original.strip():
            validacion.error(ubicacion, "'ruta' debe ser texto no vacío")
        else:
            resolved = resolver_ruta_fuente(original, ubicacion, validacion)
            if resolved is not None:
                if directorio_procesado is not None:
                    directory = f"{directorio_procesado}/originales"
                    raiz_originales = RAIZ.resolve() / "fuentes" / directory
                    if (
                        not original.startswith(f"{directory}/")
                        or raiz_originales not in resolved.parents
                    ):
                        validacion.error(ubicacion, f"'ruta' debe estar dentro de {directory}/")
                if not resolved.is_file():
                    validacion.error(ubicacion, f"el original no existe: fuentes/{original}")

        if "extracto" in entrada:
            extracto = entrada["extracto"]
            if not isinstance(extracto, str) or not extracto.strip():
                validacion.error(ubicacion, "'extracto' debe ser texto no vacío si está declarado")
            else:
                if directorio_procesado is not None:
                    esperado = f"{directorio_procesado}/extractos/{id_fuente}.md"
                    if extracto != esperado:
                        validacion.error(ubicacion, f"'extracto' debe ser {esperado}")
                resolved = resolver_ruta_fuente(extracto, ubicacion, validacion)
                if resolved is not None and not resolved.is_file():
                    validacion.error(ubicacion, f"el extracto no existe: fuentes/{extracto}")
    return ids


def validar_temas(validacion: Validacion, ids_catalogo: set[str]) -> dict[str, Path]:
    if not TEMAS.is_dir():
        return {}
    rutas_temas = sorted(TEMAS.glob("*.md"), key=lambda path: path.name.casefold())
    nombres_normalizados: dict[str, str] = {}
    temas: dict[str, Path] = {}
    temas_leidos: dict[str, tuple[dict, str]] = {}

    for path in rutas_temas:
        if not PATRON_ARCHIVO_TEMA.fullmatch(path.name):
            validacion.error(ruta_visible(path), "el nombre debe usar minúsculas separadas por guiones y terminar en .md")
        nombre_normalizado = path.name.casefold()
        if nombre_normalizado in nombres_normalizados:
            validacion.error(ruta_visible(path), f"duplica el nombre del tema {nombres_normalizados[nombre_normalizado]!r}")
        nombres_normalizados[nombre_normalizado] = path.name
        slug = path.stem
        temas[slug] = path

        result = leer_metadatos(path, validacion)
        if result is None:
            continue
        metadatos, cuerpo = result
        temas_leidos[slug] = result
        for campo in CAMPOS_TEMA:
            if campo not in metadatos:
                validacion.error(ruta_visible(path), f"falta el campo de metadatos {campo!r}")
        titulo = metadatos.get("titulo")
        if not isinstance(titulo, str) or not titulo.strip():
            validacion.error(ruta_visible(path), "'titulo' debe ser texto no vacío")
        for campo in CAMPOS_LISTA:
            value = metadatos.get(campo)
            if not isinstance(value, list):
                validacion.error(ruta_visible(path), f"'{campo}' debe ser una lista")
            elif not all(isinstance(item, str) and item.strip() for item in value):
                validacion.error(ruta_visible(path), f"'{campo}' debe contener valores de texto no vacíos")

        ids_citados = set(PATRON_CITA_FUENTE.findall(cuerpo))
        fuentes_metadatos = metadatos.get("fuentes", [])
        if isinstance(fuentes_metadatos, list):
            for item in fuentes_metadatos:
                if isinstance(item, str):
                    ids_citados.update(PATRON_CITA_FUENTE.findall(item))
        for id_fuente in sorted(ids_citados - ids_catalogo):
            validacion.error(ruta_visible(path), f"cita un ID de fuente ausente del catálogo: {id_fuente}")
        for id_fuente in sorted(ids_citados):
            if id_fuente.startswith("PR-"):
                validacion.error(
                    ruta_visible(path),
                    f"un antecedente de final no puede ser fuente de la wiki: {id_fuente}",
                )

    for slug, (metadatos, _) in temas_leidos.items():
        for campo in ("relacionados", "prerrequisitos"):
            values = metadatos.get(campo, [])
            if not isinstance(values, list):
                continue
            for destino in values:
                if not isinstance(destino, str):
                    continue
                if destino == slug:
                    validacion.error(ruta_visible(temas[slug]), f"'{campo}' apunta al mismo tema")
                elif destino not in temas:
                    validacion.error(ruta_visible(temas[slug]), f"'{campo}' apunta a un tema inexistente {destino!r}")
    return temas


def destino_enlace(destino_original: str) -> str:
    destino = destino_original.strip()
    if destino.startswith("<") and ">" in destino:
        destino = destino[1 : destino.index(">")]
    elif " " in destino:
        destino = destino.split(" ", 1)[0]
    return unquote(destino.split("#", 1)[0].split("?", 1)[0])


def validar_enlaces_markdown(validacion: Validacion, temas: dict[str, Path]) -> None:
    en_indice: set[str] = set()
    rutas_markdown = [*(RAIZ / "wiki").rglob("*.md"), *(RAIZ / "tp").rglob("*.md")]
    for path in sorted(rutas_markdown):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            validacion.error(ruta_visible(path), f"no se pudo leer como UTF-8 ({exc})")
            continue
        for raw in PATRON_ENLACE_MARKDOWN.findall(text):
            destino = destino_enlace(raw)
            if not destino or re.match(r"^[a-z][a-z0-9+.-]*:", destino, re.IGNORECASE):
                continue
            resolved = (path.parent / destino).resolve()
            if not resolved.exists():
                validacion.error(ruta_visible(path), f"enlace Markdown relativo roto: {raw!r}")
                continue
            if path == INDICE:
                try:
                    relativa = resolved.relative_to(TEMAS.resolve())
                except ValueError:
                    continue
                if len(relativa.parts) == 1 and relativa.suffix == ".md":
                    en_indice.add(relativa.stem)

    for slug, path in sorted(temas.items()):
        if slug not in en_indice:
            validacion.error(ruta_visible(path), "falta enlazar el tema desde wiki/indice.md")


def ejecutar() -> int:
    validacion = Validacion()
    validar_rutas(validacion)
    ids_catalogo = validar_catalogo(validacion)
    temas = validar_temas(validacion, ids_catalogo)
    validar_enlaces_markdown(validacion, temas)

    for mensaje in validacion.errores + validacion.advertencias:
        print(mensaje)
    if validacion.errores:
        print(f"La validación detectó {len(validacion.errores)} error(es).")
        return 1
    print(f"Validación correcta ({len(temas)} tema(s), {len(ids_catalogo)} fuente(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(ejecutar())
