import json
import tempfile
import unittest
from pathlib import Path

from app.services.editorial_config import (
    EditorialConfigError,
    load_editorial_config,
)
from app.services.pdf_engine import format_author_name, format_book_title


class EditorialConfigTests(unittest.TestCase):
    def test_repository_configuration_loads(self):
        config = load_editorial_config()
        self.assertEqual(config["page"]["format"], "A5")
        self.assertEqual(config["typography"]["family"], "EB Garamond")
        self.assertEqual(config["ornament"]["style"], "minimal")

    def test_invalid_color_is_rejected(self):
        config = {
            "page": {
                "width_mm": 148,
                "height_mm": 210,
                "margins_mm": {
                    "top": 20, "bottom": 20, "inner": 20, "outer": 17
                },
            },
            "typography": {
                "body_size_pt": 11,
                "body_leading_pt": 14,
                "footnote_size_pt": 8,
                "chapter_size_pt": 18,
                "running_header_size_pt": 7,
                "title_size_pt": 22,
                "author_size_pt": 10,
                "small_size_pt": 8,
                "paragraph_indent_mm": 5,
                "paragraph_space_after_mm": 4,
            },
            "colors": {
                "ink": "black",
                "accent": "#8A8068",
                "secondary": "#88847D",
                "paper": "#FFFFFF",
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "editorial.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaises(EditorialConfigError):
                load_editorial_config(path)

    def test_leading_must_not_be_smaller_than_body(self):
        config = {
            "page": {
                "width_mm": 148,
                "height_mm": 210,
                "margins_mm": {
                    "top": 20, "bottom": 20, "inner": 20, "outer": 17
                },
            },
            "typography": {
                "body_size_pt": 12,
                "body_leading_pt": 10,
                "footnote_size_pt": 8,
                "chapter_size_pt": 18,
                "running_header_size_pt": 7,
                "title_size_pt": 22,
                "author_size_pt": 10,
                "small_size_pt": 8,
                "paragraph_indent_mm": 5,
                "paragraph_space_after_mm": 4,
            },
            "colors": {
                "ink": "#24211D",
                "accent": "#8A8068",
                "secondary": "#88847D",
                "paper": "#FFFFFF",
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "editorial.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaises(EditorialConfigError):
                load_editorial_config(path)

    def test_book_title_uses_editorial_title_case(self):
        self.assertEqual(format_book_title("dom casmurro"), "Dom Casmurro")
        self.assertEqual(
            format_book_title("memorias postumas de bras cubas"),
            "Memorias Postumas de Bras Cubas",
        )

    def test_author_name_uses_same_editorial_title_case(self):
        self.assertEqual(format_author_name("machado de assis"), "Machado de Assis")
        self.assertEqual(format_author_name("jose de alencar"), "Jose de Alencar")


if __name__ == "__main__":
    unittest.main()
