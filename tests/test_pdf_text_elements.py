import tempfile
import unittest
from pathlib import Path

import pymupdf as fitz

from app.main import _apply_page_element_edits, _page_text_blocks, _validated_element_edit


class PdfTextElementEditorTests(unittest.TestCase):
    def make_document(self):
        document = fitz.open()
        page = document.new_page(width=420, height=595)
        page.insert_text((40, 70), "Original heading", fontsize=16)
        page.insert_textbox(
            fitz.Rect(40, 110, 360, 180),
            "A short paragraph for testing text block editing.",
            fontsize=11,
        )
        return document

    def test_extracts_text_blocks_with_geometry(self):
        document = self.make_document()
        try:
            elements = _page_text_blocks(document[0])
            self.assertGreaterEqual(len(elements), 2)
            heading = next(item for item in elements if "Original heading" in item["text"])
            self.assertEqual(len(heading["bbox"]), 4)
            self.assertGreater(heading["page_size"][0], 0)
            self.assertIn(heading["font"], {"helv", "tiro"})
        finally:
            document.close()

    def test_replaces_selected_text_block(self):
        document = self.make_document()
        try:
            elements = _page_text_blocks(document[0])
            heading = next(item for item in elements if "Original heading" in item["text"])
            edit = {
                "block_index": heading["block_index"],
                "text": "Edited heading",
                "bbox": heading["bbox"],
                "font_size": 10,
                "font": "tiro",
                "color": "#24211d",
                "align": "left",
            }
            _apply_page_element_edits(document, 0, [edit])
            text = document[0].get_text()
            self.assertIn("Edited heading", text)
            self.assertNotIn("Original heading", text)
        finally:
            document.close()

    def test_rejects_out_of_page_geometry(self):
        document = self.make_document()
        try:
            elements = _page_text_blocks(document[0])
            heading = next(item for item in elements if "Original heading" in item["text"])
            with self.assertRaises(ValueError):
                _validated_element_edit({
                    "block_index": heading["block_index"],
                    "text": "Moved heading",
                    "bbox": [-10, 10, 100, 30],
                    "font_size": 10,
                    "font": "tiro",
                    "color": "#24211d",
                    "align": "left",
                }, {item["block_index"]: item for item in elements})
        finally:
            document.close()


if __name__ == "__main__":
    unittest.main()
