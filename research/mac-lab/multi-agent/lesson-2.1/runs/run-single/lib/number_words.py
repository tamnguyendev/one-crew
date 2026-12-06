"""Spell integers from 0 to 999999 in English words."""

_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven",
         "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
         "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
         "eighty", "ninety"]


def _under_1000(n: int) -> str:
    words = []
    if n >= 100:
        words += [_ONES[n // 100], "hundred"]
        n %= 100
    if n >= 20:
        w = _TENS[n // 10]
        if n % 10:
            w += "-" + _ONES[n % 10]
        words.append(w)
    elif n > 0:
        words.append(_ONES[n])
    return " ".join(words)


def number_to_words(n: int) -> str:
    """Return the English words for n, an int in 0..999999."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError("n must be an integer")
    if not 0 <= n <= 999999:
        raise ValueError("n must be between 0 and 999999")
    if n == 0:
        return "zero"
    parts = []
    if n >= 1000:
        parts += [_under_1000(n // 1000), "thousand"]
    if n % 1000:
        parts.append(_under_1000(n % 1000))
    return " ".join(parts)
