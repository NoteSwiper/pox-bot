# Inline text processing DSL quick start

Write a short rule that tells the bot what to do with each character. The bot
evaluates the rule against the original input, then joins the results.
See [the reference](inline-dsl-generation-1.md) for all variables, functions,
supported syntax, and limitations.

## Keep or remove characters

This rule removes English vowels and keeps everything else:

```python
not is_vowel
```

For input `cat`, the rule keeps `c`, removes `a`, and keeps `t`. The result is `ct`.
In a DSL expression, `True` keeps a character and `False` removes it.

## Choose an action

Uppercase vowels and leave other characters unchanged:

```python
'upper' if is_vowel else 'keep'
```

Input `Hello!` becomes `HEllO!`. The original uppercase `H` stays uppercase.

You can also return `'lower'`, `'delete'`, or `'reverse'`. The reverse action
mirrors ASCII letters, such as `a` to `z`; it does not reverse the whole string.

## Replace a character

Return replacement text directly:

```python
'*' if is_digit else char
```

Input `Room 42` becomes `Room **`.

Repeat punctuation:

```python
char * 3 if char == '!' else char
```

Input `Hi!` becomes `Hi!!!`.

## Use position and context

Uppercase every other character, starting at index `0`:

```python
'upper' if index % 2 == 0 else 'lower'
```

Input `hello` becomes `HeLlO`.

Replace a character immediately before a question mark:

```python
'@' if next_char == '?' else char
```

Input `Hi?` becomes `H@?`. The question mark is still processed normally.

## Add randomness

```python
'upper' if chance(0.5) else 'lower'
```

Each character has a 50% chance of selecting uppercase. The output can change
between runs; the input's length and order stay the same.

## Troubleshooting

- Use `char` for the current character and `index` or `idx` for its position.
- Use expressions rather than statements such as `if` blocks or `for` loops.
- Use only the functions and string methods listed in the reference.
- If the bot returns `[DSL Error] ...`, simplify the expression and check the
  reported name, operator, or method.
- Keep ranges and replacement strings small; the DSL has no general resource budget.
