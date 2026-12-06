"""Tests for lib.number_words."""
import unittest

from lib.number_words import number_to_words


class NumberToWordsTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            0: "zero",
            21: "twenty-one",
            40: "forty",
            101: "one hundred one",
            1005: "one thousand five",
            21000: "twenty-one thousand",
            123456: "one hundred twenty-three thousand four hundred fifty-six",
            999999: "nine hundred ninety-nine thousand nine hundred ninety-nine",
        }
        for n, expected in cases.items():
            with self.subTest(n=n):
                self.assertEqual(number_to_words(n), expected)

    def test_teens_and_tens(self):
        self.assertEqual(number_to_words(12), "twelve")
        self.assertEqual(number_to_words(15), "fifteen")
        self.assertEqual(number_to_words(19), "nineteen")
        self.assertEqual(number_to_words(80), "eighty")
        self.assertEqual(number_to_words(99), "ninety-nine")

    def test_thousands(self):
        self.assertEqual(number_to_words(1000), "one thousand")
        self.assertEqual(number_to_words(100000), "one hundred thousand")
        self.assertEqual(number_to_words(110000), "one hundred ten thousand")

    def test_invalid(self):
        for bad in (-1, 1000000, 1.0, "5", None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    number_to_words(bad)


if __name__ == "__main__":
    unittest.main()
