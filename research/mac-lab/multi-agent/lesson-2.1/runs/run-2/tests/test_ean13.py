import unittest

from lib.ean13 import check_digit, is_valid


class CheckDigitTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(check_digit("400638133393"), 1)

    def test_zero_result(self):
        self.assertEqual(check_digit("000000000000"), 0)

    def test_invalid(self):
        for bad in ["", "12345678901", "1234567890123", "40063813339a",
                    "40063813339 ", None, 400638133393, b"400638133393"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    check_digit(bad)


class IsValidTests(unittest.TestCase):
    def test_valid(self):
        self.assertIs(is_valid("4006381333931"), True)

    def test_wrong_check_digit(self):
        self.assertIs(is_valid("4006381333932"), False)

    def test_invalid_inputs(self):
        for bad in ["", "400638133393", "40063813339311", "400638133393x",
                    None, 4006381333931, b"4006381333931"]:
            with self.subTest(bad=bad):
                self.assertIs(is_valid(bad), False)


if __name__ == "__main__":
    unittest.main()
