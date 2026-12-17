# Inline text processing DSL reference

The predicate DSL evaluates one Python-like expression for each character in
the original input. Its result tells the text transformer what to do with that
character. Start with [the quick start](inline-dsl-generation-2.md) for examples.

The implementation is in [the evaluator](../src/poxbot/dsl/predicate_parser.py)
and [the predicate transformer](../src/poxbot/features/text_transform/transformers/predicate.py).
This guide covers string expressions; Python callable predicates have separate
behavior and are not part of this DSL.

## Results and actions

| Result | Effect |
| --- | --- |
| `True` or `'keep'` | Keep the original character. |
| `False` or `'delete'` | Remove the character. |
| `'upper'` | Convert the character to uppercase. |
| `'lower'` | Convert the character to lowercase. |
| `'reverse'` | Mirror ASCII letters: `a` becomes `z`, `B` becomes `Y`. Other characters are unchanged. |
| Any other string | Insert that string as replacement text. |
| `None` | Keep the original character. |

Other result types are converted to strings. The action names `upper`, `lower`,
`reverse`, `delete`, and `keep` are also available as unquoted identifiers.
`reverse` mirrors letters; it does not reverse the input's character order.

## Character context

Context always refers to the original text, including characters already processed.

| Variable | Type | Meaning |
| --- | --- | --- |
| `char` | `str` | Current character. |
| `index`, `idx` | `int` | Zero-based position in the text. |
| `rev_idx` | `int` | Position counted from the end; the last character is `0`. |
| `word_idx` | `int` | Position after the most recent literal space; whitespace characters themselves receive `0`. |
| `prev_char`, `next_char` | `str` | Neighboring character, or `''` at the corresponding boundary. |
| `text_before`, `text_after` | `str` | Text before or after the current character, excluding it. |
| `total_len` | `int` | Original input length. |
| `code` | `int` | Unicode code point of the current character. |
| `is_alpha` | `bool` | Whether `char.isalpha()` is true. |
| `is_digit` | `bool` | Whether `char.isdigit()` is true, including applicable Unicode digits. |
| `is_vowel` | `bool` | Whether the character is an English vowel, ignoring case. |
| `is_space` | `bool` | Whether `char.isspace()` is true. |

Use `char`; there is no `c` alias. Word positions use literal spaces as
boundaries, so tabs and newlines do not start a new word for the following character.

## Functions and methods

| Function | Behavior |
| --- | --- |
| `chance(p)` | Return whether a random value in `[0, 1)` is below `p`; use probabilities from `0.0` to `1.0`. |
| `rmatch(pattern)` | Match an RE2 pattern against the beginning of the current character. |
| `leet(value)` | Map `a/e/i/o/s` to `4/3/1/0/5`, ignoring case; return other values unchanged. |
| `swap(value)` | Apply string case swapping. |
| `find_char(sub)` | Find the first occurrence in the original text; return `-1` when absent. |
| `range(...)` | Accept Python-style range arguments and return a list truncated to its first 1,000 elements. |

Allowed string methods are `.upper()`, `.lower()`, `.swapcase()`, `.title()`,
`.startswith(prefix)`, and `.endswith(suffix)`. Use positional arguments.
Dictionary methods such as `.get()` are not supported.

## Expressions

Supported expression forms include:

- Comparisons: `==`, `!=`, `<`, `<=`, `>`, `>=`, and `in`.
- Logic: `and`, `or`, and `not`, with short-circuit evaluation.
- Arithmetic: `+`, binary `-`, `*`, `/`, `//`, `%`, and `**`.
- Conditional expressions: `value_if_true if condition else value_if_false`.
- List, tuple, and dictionary literals.
- Indexing and slicing of strings, lists, and tuples.

Unary numeric signs, dictionary indexing, comprehensions, assignments, loops,
function definitions, and imports are not supported.

Aliases include `&&` for `and`, `||` for `or`, `eq` and `is` for `==`, and
`neq` for `!=`. Alias replacement happens before parsing, including inside
quoted strings, so avoid these tokens in replacement text when you need them
preserved literally.

## Examples

Capitalize vowels, delete digits, and preserve everything else:

```python
'upper' if is_vowel else ('delete' if is_digit else 'keep')
```

Input `Hello 123 world!` becomes `HEllO  wOrld!`.

Repeat exclamation marks three times:

```python
char * 3 if char == '!' else char
```

Convert the first character after each literal space to leetspeak:

```python
leet(char) if word_idx == 0 else 'lower'
```

Replace the current character with `@` when the next character is `?`;
otherwise replace `s` with `$` and `i` with `1`:

```python
'@' if next_char == '?' else (
    '$' if char.lower() == 's' else ('1' if char.lower() == 'i' else char)
)
```

## Errors and limits

The evaluator validates AST nodes, restricts callable functions and string
methods, and limits recursive evaluation depth to 50. Regular expressions use
RE2, whose supported syntax differs from Python's `re` module.

The `range()` result is truncated after constructing the list. This is not a
general memory, output-size, or execution-time limit. Keep expressions and
requested ranges small; these restrictions do not guarantee bounded resource use.

On a parse or evaluation error, the evaluator records an error and returns a
keep action for the affected evaluation. The predicate transformer reports
the recorded error as `[DSL Error] ...` instead of returning partially transformed text.
