# Task 02: Spell numbers in English

Implement `number_to_words(n: int) -> str` in `lib/number_words.py`.
Include a module docstring. Write tests in `tests/test_number_words.py`
using Python's `unittest`.

## Required behavior

- Accept integers from 0 through 999999, inclusive.
  Raise `ValueError` for a non-integer or a value outside that range.
- Return lowercase English words with a single space between words.
  Omit commas and the word "and".
- Use the standard English spellings for 10 through 19 and for the tens,
  including "twelve", "fifteen", "forty", and "eighty".
- For values from 21 through 99 with a nonzero units digit, join the tens
  and units with a hyphen, as in "twenty-one".
- Use the singular forms "hundred" and "thousand".
- Read the group before "thousand" the same way you would read it on its
  own. Skip empty groups and use "zero" for 0.

## Examples

| Input | Expected output |
|---|---|
| 0 | zero |
| 21 | twenty-one |
| 40 | forty |
| 101 | one hundred one |
| 1005 | one thousand five |
| 21000 | twenty-one thousand |
| 123456 | one hundred twenty-three thousand four hundred fifty-six |
| 999999 | nine hundred ninety-nine thousand nine hundred ninety-nine |

Edit only `lib/number_words.py` and `tests/test_number_words.py`.