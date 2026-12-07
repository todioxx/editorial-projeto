import unittest

from app.main import analyze_text_content


class TextAnalysisTests(unittest.TestCase):
    def test_counts_text_without_detecting_chapters(self):
        source = "CAPÍTULO I\n\nPrimeiro parágrafo.\n\nCAPÍTULO II\n\nSegundo parágrafo."
        result = analyze_text_content(source)
        self.assertEqual(result["chapters"], 0)
        self.assertEqual(result["section_count"], 0)
        self.assertEqual(result["paragraphs"], 4)
        self.assertGreater(result["words"], 0)
        self.assertTrue(result["has_text"])
        self.assertIn("manualmente", result["notice"])

    def test_counts_only_manually_registered_sections(self):
        source = "CAPÍTULO I\n\nTexto.\n\nCAPÍTULO II\n\nTexto."
        sections = [
            {"kind": "chapter", "title": "Abertura"},
            {"kind": "chapter", "title": "Desenvolvimento"},
            {"kind": "part", "title": "Parte I"},
        ]
        result = analyze_text_content(source, sections)
        self.assertEqual(result["chapters"], 2)
        self.assertEqual(result["section_count"], 3)

    def test_empty_text_is_reported(self):
        result = analyze_text_content("")
        self.assertFalse(result["has_text"])
        self.assertEqual(result["words"], 0)
        self.assertEqual(result["chapters"], 0)


if __name__ == "__main__":
    unittest.main()
