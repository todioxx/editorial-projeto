from app.services.pdf_engine import _roman_numeral


def test_roman_numerals_for_chapter_sequence():
    assert [_roman_numeral(value) for value in (1, 2, 3, 4, 5, 9, 10, 14, 40, 49, 90, 400, 944, 2026)] == [
        "I", "II", "III", "IV", "V", "IX", "X", "XIV", "XL", "XLIX",
        "XC", "CD", "CMXLIV", "MMXXVI",
    ]


def test_roman_numeral_rejects_zero_and_negative_values():
    for value in (0, -1):
        try:
            _roman_numeral(value)
        except ValueError as error:
            assert "começa em I" in str(error)
        else:
            raise AssertionError("Números romanos devem começar em I.")
