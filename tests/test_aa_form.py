"""The tall `ါ` / short `ာ` rule: the printed Sixth Synod books, as in `@winmetta/pali-script`."""

import unittest

from pali_myanmar_dicts.translit import iast_to_myanmar

# Tall after ခ ဂ င ဒ ပ ဝ (the top letter of a stack), short elsewhere; a medial makes it short,
# except ဒွ ခွ ဝှ.
CASES = [
    ("sikkhā", "သိက္ခာ"),
    ("dānaṃ", "ဒါနံ"),
    ("buddhā", "ဗုဒ္ဓါ"),
    ("jivhā", "ဇိဝှါ"),
    ("paññā", "ပညာ"),
    ("dvāra", "ဒွါရ"),
    ("maggā", "မဂ္ဂါ"),
    ("kāya", "ကာယ"),
    ("sāra", "သာရ"),
    ("khā", "ခါ"),
    ("hatthā", "ဟတ္ထာ"),
]


class AaFormTests(unittest.TestCase):
    def test_tall_and_short_aa(self) -> None:
        for iast, myanmar in CASES:
            with self.subTest(iast=iast):
                self.assertEqual(iast_to_myanmar(iast), myanmar)


if __name__ == "__main__":
    unittest.main()
