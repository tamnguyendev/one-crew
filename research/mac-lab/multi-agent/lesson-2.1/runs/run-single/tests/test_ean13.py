import unittest

from lib.ean13 import check_digit, is_valid


class TestEan13(unittest.TestCase):
    def test_check_digit(self):
        self.assertEqual(check_digit("400638133393"), 1)
        self.assertEqual(check_digit("000000000000"), 0)

    def test_check_digit_invalid(self):
        for bad in ["", "12345", "40063813339", "4006381333931", "40063813339a", None, 123]:
            with self.assertRaises(ValueError):
                check_digit(bad)

    def test_is_valid(self):
        self.assertIs(is_valid("4006381333931"), True)
        self.assertIs(is_valid("4006381333932"), False)

    def test_is_valid_bad_input(self):
        for bad in ["", "400638133393", "400638133393a", None, 4006381333931]:
            self.assertIs(is_valid(bad), False)


if __name__ == "__main__":
    unittest.main()
