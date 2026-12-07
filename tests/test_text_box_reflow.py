import tempfile
import unittest
from pathlib import Path

import fitz
from reportlab.pdfgen import canvas

from app.main import _page_text_blocks, _reflow_blocks_below


class TextBoxReflowTests(unittest.TestCase):
    def test_expanding_a_text_frame_pushes_following_blocks_down(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "page.pdf"
            page_pdf = canvas.Canvas(str(pdf_path), pagesize=(420, 595))
            page_pdf.drawString(40, 540, "FIRST BLOCK")
            page_pdf.drawString(40, 430, "SECOND BLOCK")
            page_pdf.drawString(40, 320, "THIRD BLOCK")
            page_pdf.save()

            with fitz.open(pdf_path) as document:
                blocks = _page_text_blocks(document[0])
                self.assertGreaterEqual(len(blocks), 3)
                first, second, third = blocks[:3]
                expanded = dict(first)
                expanded["bbox"] = list(first["bbox"])
                expanded["bbox"][3] += 110
                edits = [expanded]

                result = _reflow_blocks_below(
                    document, 0, edits, first["block_index"], {}
                )
                moved = {item["block_index"]: item for item in result}

                self.assertGreater(
                    moved[second["block_index"]]["bbox"][1],
                    second["bbox"][1],
                )
                self.assertAlmostEqual(
                    moved[second["block_index"]]["bbox"][1],
                    expanded["bbox"][3],
                    delta=0.1,
                )
                # A third block with enough existing whitespace stays anchored.
                self.assertAlmostEqual(
                    moved.get(third["block_index"], third)["bbox"][1],
                    third["bbox"][1],
                    delta=0.1,
                )

    def test_reflow_rejects_content_that_would_leave_page(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "page.pdf"
            page_pdf = canvas.Canvas(str(pdf_path), pagesize=(420, 200))
            page_pdf.drawString(40, 150, "FIRST BLOCK")
            page_pdf.drawString(40, 30, "SECOND BLOCK")
            page_pdf.save()

            with fitz.open(pdf_path) as document:
                blocks = _page_text_blocks(document[0])
                first, second = blocks[:2]
                expanded = dict(first)
                expanded["bbox"] = list(first["bbox"])
                expanded["bbox"][3] += 135
                with self.assertRaises(ValueError):
                    _reflow_blocks_below(
                        document, 0, [expanded], first["block_index"], {}
                    )


if __name__ == "__main__":
    unittest.main()
