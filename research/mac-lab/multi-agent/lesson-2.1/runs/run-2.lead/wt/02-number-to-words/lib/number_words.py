"""Spell integers from 0 through 999999 as lowercase English words."""

_ONES = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
    "sixteen", "seventeen", "eighteen", "nineteen",
]
_TENS = [
    "", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
    "eighty", "ninety",
]


def _below_thousand(n):
    """Return words for 1..999 (no zero handling)."""
    words = []
    hundreds, rest = divmod(n, 100)
    if hundreds:
        words.append(_ONES[hundreds])
        words.append("hundred")
    if rest:
        if rest < 20:
            words.append(_ONES[rest])
        else:
            tens, units = divmod(rest, 10)
            word = _TENS[tens]
            if units:
                word += "-" + _ONES[units]
            words.append(word)
    return " ".join(words)


def number_to_words(n):
    """Return the English words for integer n in 0..999999.

    Raises ValueError for non-integers (including bool) or out-of-range values.
    """
    if not isinstance(n, int) or isinstance(n, bool):
        raise ValueError("n must be an integer")
    if n < 0 or n > 999999:
        raise ValueError("n must be between 0 and 999999")
    if n == 0:
        return "zero"
    thousands, rest = divmod(n, 1000)
    parts = []
    if thousands:
        parts.append(_below_thousand(thousands))
        parts.append("thousand")
    if rest:
        parts.append(_below_thousand(rest))
    return " ".join(parts)
