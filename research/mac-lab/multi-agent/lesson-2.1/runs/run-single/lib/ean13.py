"""EAN-13 barcode check digit calculation and validation."""


def _is_digits(s) -> bool:
    return isinstance(s, str) and s.isascii() and s.isdigit()


def check_digit(first12: str) -> int:
    """Return the EAN-13 check digit for a string of exactly 12 digits."""
    if not _is_digits(first12) or len(first12) != 12:
        raise ValueError("first12 must be a string of exactly 12 digits")
    total = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(first12))
    return (10 - total % 10) % 10


def is_valid(code: str) -> bool:
    """Return True if code is 13 digits with a correct check digit."""
    if not _is_digits(code) or len(code) != 13:
        return False
    return int(code[12]) == check_digit(code[:12])
