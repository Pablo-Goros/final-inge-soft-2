from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "herramientas"))

from extraer_office import AVISO_VISUAL, extraer  # noqa: E402


class PruebasExtraccionOffice(unittest.TestCase):
    def test_extrae_parrafos_encabezados_y_tablas_docx(self) -> None:
        from docx import Document

        with tempfile.TemporaryDirectory() as directory:
            temporal = Path(directory)
            fuente = temporal / "fuente.docx"
            salida = temporal / "OFF-001.md"
            document = Document()
            document.add_heading("Tema de la materia", level=1)
            document.add_paragraph("Una explicación consultable.")
            table = document.add_table(rows=2, cols=2)
            table.cell(0, 0).text = "Término"
            table.cell(0, 1).text = "Significado"
            table.cell(1, 0).text = "A | B"
            table.cell(1, 1).text = "Primero\nSegundo"
            document.save(fuente)

            advertencias = extraer(fuente, salida)
            text = salida.read_text(encoding="utf-8")

            self.assertEqual(advertencias, 0)
            self.assertIn("# Extracto de fuente: OFF-001", text)
            self.assertIn("## Tema de la materia", text)
            self.assertIn("Una explicación consultable.", text)
            self.assertIn("| Término | Significado |", text)
            self.assertIn(r"| A \| B | Primero<br>Segundo |", text)

    def test_extrae_texto_tabla_y_notas_pptx(self) -> None:
        from pptx import Presentation
        from pptx.util import Inches

        with tempfile.TemporaryDirectory() as directory:
            temporal = Path(directory)
            fuente = temporal / "fuente.pptx"
            salida = temporal / "OFF-002.md"
            presentation = Presentation()
            slide = presentation.slides.add_slide(presentation.slide_layouts[5])
            slide.shapes.title.text = "Arquitectura"
            table_shape = slide.shapes.add_table(
                2, 2, Inches(1), Inches(2), Inches(6), Inches(1)
            )
            table_shape.table.cell(0, 0).text = "Capa"
            table_shape.table.cell(0, 1).text = "Función"
            table_shape.table.cell(1, 0).text = "Wiki"
            table_shape.table.cell(1, 1).text = "Conocimiento"
            slide.notes_slide.notes_text_frame.text = "Explicá el límite."
            presentation.save(fuente)

            advertencias = extraer(fuente, salida)
            text = salida.read_text(encoding="utf-8")

            self.assertEqual(advertencias, 0)
            self.assertIn("## Diapositiva 1", text)
            self.assertIn("Arquitectura", text)
            self.assertIn("| Capa | Función |", text)
            self.assertIn("### Notas del presentador", text)
            self.assertIn("Explicá el límite.", text)

    def test_marca_diapositivas_con_imagenes(self) -> None:
        from base64 import b64decode
        from pptx import Presentation
        from pptx.util import Inches

        one_pixel_png = b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMA"
            "ASsJTYQAAAAASUVORK5CYII="
        )
        with tempfile.TemporaryDirectory() as directory:
            temporal = Path(directory)
            fuente = temporal / "visual.pptx"
            picture = temporal / "pixel.png"
            salida = temporal / "OFF-003.md"
            picture.write_bytes(one_pixel_png)
            presentation = Presentation()
            slide = presentation.slides.add_slide(presentation.slide_layouts[6])
            slide.shapes.add_picture(str(picture), Inches(1), Inches(1))
            presentation.save(fuente)

            advertencias = extraer(fuente, salida)

            self.assertEqual(advertencias, 1)
            self.assertIn(AVISO_VISUAL, salida.read_text(encoding="utf-8"))

    def test_rechaza_extensiones_incompatibles(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporal = Path(directory)
            fuente = temporal / "fuente.txt"
            fuente.write_text("texto", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, r"\.docx, \.pptx"):
                extraer(fuente, temporal / "salida.md")


if __name__ == "__main__":
    unittest.main()
