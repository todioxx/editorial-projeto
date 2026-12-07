import unittest

import pymupdf as fitz

from app.main import _fit_text_frame


class SmartTextFitTests(unittest.TestCase):
    def test_text_frame_expands_to_fit_added_content(self):
        document = fitz.open()
        try:
            page = document.new_page(width=220, height=300)
            edit = {
                "bbox": [20, 20, 105, 35],
                "text": "Uma frase ampliada para testar a expansão automática da caixa de texto sem bloquear a edição.",
                "font": "tiro",
                "font_size": 11.0,
                "align": "left",
            }

            result = _fit_text_frame(page, edit)

            self.assertGreater(result["bbox"][3], 35)
            self.assertEqual(result["font_size"], 11.0)
            probe = fitz.open()
            try:
                probe_page = probe.new_page(width=220, height=300)
                spare = probe_page.insert_textbox(
                    fitz.Rect(result["bbox"]),
                    result["text"],
                    fontname=result["font"],
                    fontsize=result["font_size"],
                    align=fitz.TEXT_ALIGN_LEFT,
                    lineheight=1.15,
                )
                self.assertGreaterEqual(spare, 0)
            finally:
                probe.close()
        finally:
            document.close()

    def test_text_that_exceeds_page_returns_actionable_error(self):
        document = fitz.open()
        try:
            page = document.new_page(width=120, height=90)
            edit = {
                "bbox": [10, 10, 45, 20],
                "text": "conteúdo " * 500,
                "font": "tiro",
                "font_size": 11.0,
                "align": "left",
            }
            with self.assertRaisesRegex(ValueError, "Editor do texto do livro"):
                _fit_text_frame(page, edit)
        finally:
            document.close()


if __name__ == "__main__":
    unittest.main()
