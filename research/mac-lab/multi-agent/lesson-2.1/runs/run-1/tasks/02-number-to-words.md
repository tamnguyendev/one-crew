# Task 02: spell numbers in English

Write the module `lib/number_words.py` (with a module docstring at the top) and the test `tests/test_number_words.py` (unittest).

Required interface: `number_to_words(n: int) -> str`, for 0 <= n <= 999999. Outside that range, or if `n` is not an int, raise `ValueError`.
Lowercase, words separated by a single space, no capital letters, no commas.

Rules: numbers 21 to 99 that are not a multiple of ten use a hyphen between tens and units ("twenty-one", "ninety-nine");
there is no "and" anywhere ("one hundred one", not "one hundred and one"); the teens are irregular words
(eleven, twelve, thirteen, fourteen, fifteen, sixteen, seventeen, eighteen, nineteen); the tens are twenty, thirty,
forty, fifty, sixty, seventy, eighty, ninety (note "forty", not "fourty"); "hundred" and "thousand" are never
pluralized; a group of three digits is spelled out the same way before "thousand" as on its own
("twenty-one thousand"); a zero group is skipped entirely ("one thousand five", not "one thousand zero hundred five").

Answer table:

| number | words |
|---|---|
| 0 | zero |
| 5 | five |
| 10 | ten |
| 11 | eleven |
| 15 | fifteen |
| 20 | twenty |
| 21 | twenty-one |
| 40 | forty |
| 45 | forty-five |
| 99 | ninety-nine |
| 100 | one hundred |
| 101 | one hundred one |
| 110 | one hundred ten |
| 115 | one hundred fifteen |
| 205 | two hundred five |
| 1000 | one thousand |
| 1005 | one thousand five |
| 1010 | one thousand ten |
| 2021 | two thousand twenty-one |
| 21000 | twenty-one thousand |
| 100000 | one hundred thousand |
| 123456 | one hundred twenty-three thousand four hundred fifty-six |
| 999999 | nine hundred ninety-nine thousand nine hundred ninety-nine |

Edit only the two files above.
