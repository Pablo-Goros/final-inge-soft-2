"""Comprueba la separación de antecedentes y fuentes teóricas."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

from herramientas import validar_repo


class PruebasValidacionFuentes(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.root = Path(self.temporal.name)
        self.catalog = self.root / "fuentes/catalogo.yaml"
        self.temas = self.root / "wiki/temas"
        self.temas.mkdir(parents=True)
        for relativa in (
            "fuentes/practica-procesada/originales/consigna.pdf",
            "fuentes/teoria-procesada/originales/clase.pdf",
            "fuentes/practica-procesada/extractos/PR-001.md",
            "fuentes/teoria-procesada/extractos/OFF-001.md",
        ):
            path = self.root / relativa
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        for name, value in (("RAIZ", self.root), ("CATALOGO", self.catalog), ("TEMAS", self.temas)):
            self.enterContext(patch.object(validar_repo, name, value))
        self.entrada = {
            "id": "PR-001",
            "titulo": "Consigna de un final anterior",
            "tipo": "practica",
            "clase": "consigna",
            "casos": ["caso-de-ejemplo"],
            "ruta": "practica-procesada/originales/consigna.pdf",
            "extracto": "practica-procesada/extractos/PR-001.md",
        }

    def validar_entrada(self, entrada=None, **changes):
        entrada = self.entrada if entrada is None else entrada
        self.catalog.write_text(
            yaml.safe_dump({"fuentes": [entrada | changes]}), encoding="utf-8"
        )
        result = validar_repo.Validacion()
        ids = validar_repo.validar_catalogo(result)
        return result, ids

    def test_entrada_de_practica_valida(self):
        result, ids = self.validar_entrada()
        self.assertEqual(result.errores, [])
        self.assertEqual(ids, {"PR-001"})

    def test_practica_exige_id_ruta_y_extracto_coherentes(self):
        for changes, mensaje in (
            ({"id": "OFF-001"}, "prefijo del ID"),
            ({"ruta": "teoria-procesada/originales/clase.pdf"}, "'ruta' debe estar dentro de"),
            ({"extracto": "teoria-procesada/extractos/OFF-001.md"}, "'extracto' debe ser"),
            ({"tipo": "oficial"}, "prefijo del ID"),
            ({"tipo": []}, "'tipo' debe ser"),
            ({"clase": "desconocidos"}, "'clase' debe ser"),
            ({"casos": ["Formato inválido"]}, "identificadores en minúsculas"),
            ({"casos": ["caso-de-ejemplo", "caso-de-ejemplo"]}, "identificadores distintos"),
            (
                {"ruta": "practica-procesada/originales/../../teoria-procesada/originales/clase.pdf"},
                "'ruta' debe estar dentro de",
            ),
        ):
            with self.subTest(changes=changes):
                result, _ = self.validar_entrada(**changes)
                self.assertTrue(any(mensaje in error for error in result.errores), result.errores)

    def test_fuente_teorica_valida(self):
        entrada = {
            "id": "OFF-001",
            "tipo": "oficial",
            "titulo": "Clase",
            "ruta": "teoria-procesada/originales/clase.pdf",
            "extracto": "teoria-procesada/extractos/OFF-001.md",
        }
        result, _ = self.validar_entrada(entrada)
        self.assertEqual(result.errores, [])

        result, _ = self.validar_entrada(entrada, clase="consigna", casos=["caso-de-ejemplo"])
        self.assertTrue(any("solo se admiten para fuentes de práctica" in error for error in result.errores))

    def test_wiki_rechaza_practica_en_metadatos_o_texto(self):
        _, ids = self.validar_entrada()
        for fuentes_metadatos, cuerpo in ((["PR-001"], ""), ([], "Consigna [PR-001, p. 1]")):
            with self.subTest(fuentes_metadatos=fuentes_metadatos, cuerpo=cuerpo):
                metadatos = {
                    "titulo": "Concepto", "alias": [], "fuentes": fuentes_metadatos,
                    "relacionados": [], "prerrequisitos": [],
                }
                (self.temas / "concepto.md").write_text(
                    "---\n" + yaml.safe_dump(metadatos) + "---\n" + cuerpo,
                    encoding="utf-8",
                )
                result = validar_repo.Validacion()
                validar_repo.validar_temas(result, ids)
                self.assertTrue(any("no puede ser fuente de la wiki" in error for error in result.errores))


if __name__ == "__main__":
    unittest.main()
