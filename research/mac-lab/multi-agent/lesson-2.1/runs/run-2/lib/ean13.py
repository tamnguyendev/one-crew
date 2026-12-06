"""EAN-13 barcode helpers: compute the check digit and validate codes."""


def _is_digits(s, length):
    return (
        isinstance(s, str)
        and len(s) == length
        and all(c in "0123456789" for c in s)
    )


def check_digit(first12: str) -> int:
    """Return the EAN-13 check digit for a string of exactly 12 digits.

    Digits at odd positions (1-based, from the left) are summed with three
    times the digits at even positions; the result is (10 - total % 10) % 10.
    Raises ValueError for invalid input.
    """
    if not _is_digits(first12, 12):
        raise ValueError("first12 must be a string of exactly 12 digits")
    digits = [int(c) for c in first12]
    total = sum(digits[0::2]) + 3 * sum(digits[1::2])
    return (10 - total % 10) % 10


def is_valid(code: str) -> bool:
    """Return True if code is 13 digits whose last digit is the check digit."""
    if not _is_digits(code, 13):
        return False
    return int(code[12]) == check_digit(code[:12])
