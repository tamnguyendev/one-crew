import unittest

from lib.number_words import number_to_words


class TestNumberWords(unittest.TestCase):
    def test_examples(self):
        cases = {
            0: "zero", 12: "twelve", 15: "fifteen", 21: "twenty-one",
            40: "forty", 80: "eighty", 101: "one hundred one",
            1005: "one thousand five", 21000: "twenty-one thousand",
            100000: "one hundred thousand",
            123456: "one hundred twenty-three thousand four hundred fifty-six",
            999999: "nine hundred ninety-nine thousand nine hundred ninety-nine",
        }
        for n, w in cases.items():
            self.assertEqual(number_to_words(n), w)

    def test_invalid(self):
        for bad in [-1, 1000000, 1.5, "5", None, True]:
            with self.assertRaises(ValueError):
                number_to_words(bad)


if __name__ == "__main__":
    unittest.main()
