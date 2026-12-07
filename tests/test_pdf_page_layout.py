import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from app.main import _apply_page_layout


class PdfPageLayoutTests(unittest.TestCase):
    def test_reorder_duplicate_and_insert_blank_pages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "base.pdf"
            output = root / "output.pdf"

            writer = PdfWriter()
            first = writer.add_blank_page(width=420, height=595)
            first.merge_page(_text_overlay("FIRST"))
            second = writer.add_blank_page(width=420, height=595)
            second.merge_page(_text_overlay("SECOND"))
            with base.open("wb") as stream:
                writer.write(stream)

            _apply_page_layout(base, output, [
                {"source": 1, "blank": False},
                {"blank": True},
                {"source": 0, "blank": False},
                {"source": 1, "blank": False},
            ])

            result = PdfReader(str(output))
            self.assertEqual(len(result.pages), 4)
            self.assertIn("SECOND", result.pages[0].extract_text())
            self.assertEqual(result.pages[1].extract_text().strip(), "")
            self.assertIn("FIRST", result.pages[2].extract_text())
            self.assertIn("SECOND", result.pages[3].extract_text())


def _text_overlay(value):
    from io import BytesIO
    from reportlab.pdfgen import canvas

    stream = BytesIO()
    page = canvas.Canvas(stream, pagesize=(420, 595))
    page.drawString(40, 550, value)
    page.save()
    stream.seek(0)
    return PdfReader(stream).pages[0]


if __name__ == "__main__":
    unittest.main()
