import unittest

from app.main import analyze_text_content


class TextAnalysisTests(unittest.TestCase):
    def test_counts_text_and_recognizes_chapters(self):
        source = "CAPÍTULO I\n\nPrimeiro parágrafo.\n\nCAPÍTULO II\n\nSegundo parágrafo."
        result = analyze_text_content(source)
        self.assertEqual(result["chapters"], 2)
        self.assertEqual(result["paragraphs"], 4)
        self.assertGreater(result["words"], 0)
        self.assertTrue(result["has_text"])

    def test_does_not_claim_to_detect_bibliographic_metadata(self):
        result = analyze_text_content("Texto sem cabeçalho bibliográfico.")
        self.assertFalse(result["metadata_detected"])
        self.assertIn("confirmados", result["notice"])

    def test_empty_text_is_reported(self):
        result = analyze_text_content("")
        self.assertFalse(result["has_text"])
        self.assertEqual(result["words"], 0)
        self.assertEqual(result["chapters"], 0)


if __name__ == "__main__":
    unittest.main()
