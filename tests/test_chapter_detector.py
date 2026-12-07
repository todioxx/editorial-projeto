import unittest

from app.services.chapter_detector import detect_sections


class ChapterDetectorTests(unittest.TestCase):
    def test_detects_explicit_chapter_labels(self):
        source = "Introdução\n\nCAPÍTULO I\n\nTexto do capítulo.\n\nCapítulo 2: A viagem\n\nOutro texto."
        sections = detect_sections(source)
        self.assertEqual([item["kind"] for item in sections], ["introduction", "chapter", "chapter"])
        self.assertEqual(sections[1]["title"], "Capítulo I")
        self.assertEqual(sections[2]["title"], "Capítulo 2 — A viagem")

    def test_detects_roman_and_arabic_headings(self):
        source = "I — A infância\n\nTexto.\n\n2. A chegada\n\nTexto."
        sections = detect_sections(source)
        self.assertEqual(len(sections), 2)
        self.assertEqual(sections[0]["title"], "Capítulo I — A infância")
        self.assertEqual(sections[1]["title"], "Capítulo 2 — A chegada")

    def test_detects_named_parts_and_front_matter(self):
        source = "PRIMEIRA PARTE\n\nPREFÁCIO\n\nTexto.\n\nCAPÍTULO I"
        sections = detect_sections(source)
        self.assertEqual(sections[0]["kind"], "part")
        self.assertEqual(sections[1]["kind"], "preface")
        self.assertEqual(sections[2]["kind"], "chapter")

    def test_flags_unambiguous_typographic_guess_for_review(self):
        source = "A CASA ABANDONADA\n\nTexto do capítulo."
        sections = detect_sections(source)
        self.assertEqual(len(sections), 1)
        self.assertLess(sections[0]["confidence"], 0.8)

    def test_detects_unnumbered_title_case_as_review_candidate(self):
        source = "A casa abandonada\\n\\nTexto do capítulo."
        sections = detect_sections(source)
        self.assertEqual(len(sections), 1)
        self.assertEqual(sections[0]["title"], "A casa abandonada")
        self.assertLess(sections[0]["confidence"], 0.8)

    def test_ignores_ordinary_prose(self):
        source = "Este é um parágrafo comum.\n\nOutro parágrafo continua a narrativa."
        self.assertEqual(detect_sections(source), [])

    def test_offsets_point_to_heading_text(self):
        source = "  CAPÍTULO I  \n\nTexto."
        section = detect_sections(source)[0]
        self.assertEqual(source[section["start_offset"]:section["end_offset"]], "CAPÍTULO I")


if __name__ == "__main__":
    unittest.main()
