# calcy
calcy is a calculator window with a typed-expression field, an on-screen keypad and a scrolling history; the expressions you enter are parsed into a syntax tree and walked by hand, never passed to Python's eval.

## Security model (the interesting part)

A calculator that lets you type formulas is tempting to build around `eval()`, and that is dangerous: `eval` will happily run `__import__('os').system(...)`. calcy takes a different route.

1. The text is cleaned (`^` becomes `**`, the multiplication and division signs are mapped to `*` and `/`) and capped at 200 characters.
2. `ast.parse(text, mode="eval")` turns it into a tree. Nothing is executed at this stage.
3. A small recursive function visits the tree and allows only these node types: numeric constants, a few named constants, unary plus and minus, the seven arithmetic operators, and calls to a fixed table of maths functions.
4. Anything else (attribute access, strings, subscripts, lambdas, comprehensions, names it does not know, keyword arguments) raises an error that is shown in the window.

Powers are limited to an exponent of 10,000 in magnitude so that `9**9**9` cannot freeze the program. Division by zero, overflow and domain errors such as `sqrt(-1)` are caught and reported in red.

## Install and start

Python 3.8+ and tkinter. Nothing else.

```
python3 app.py
```

Packaged release: `python3 calcy.pyz`.

## What you can type

| Kind | Examples |
| --- | --- |
| Operators | `+  -  *  /  //  %  **` and `^` for power |
| Grouping | `(1 + 2) * 3` |
| Constants | `pi`, `e` |
| Previous result | `ans` |
| Functions | `sqrt`, `sin`, `cos`, `tan`, `ln`, `log` (base 10), `abs`, `round`, `floor`, `ceil`, `exp`, `fact` |

Trig functions work in radians. `round(x, 2)` accepts the optional second argument; the other functions take one. `fact(5)` gives 120 and refuses negatives and non-integers.

Results that are whole numbers print without a decimal point; others use up to twelve significant digits. A result that is infinite, not a number or complex is rejected.

## Using the window

- Type in the field and press **Enter**, or use the keypad: digits, brackets, `+ - * / ^ % .`, `=`, plus `C` (clear), `Del` (delete last character) and `ans`.
- The result shows under the field in green, or the error in red.
- **Up** and **Down** in the field walk through earlier expressions, like a shell.
- Double-click any history line to put its expression back in the field.

## Shortcuts

| Key | Action |
| --- | --- |
| Enter | Calculate |
| Up / Down | Previous / next expression from history |
| Esc | Clear the field and the result |
| Ctrl+L | Clear the history list |
| Ctrl+Q | Quit |

## Persistence

The most recent 200 calculations are saved after each successful one:

- Linux and macOS: `~/.config/calcy/history.json`
- Windows: `%APPDATA%\calcy\history.json`

The file is a list of `{"expr": ..., "result": ...}` pairs. Failed attempts are not recorded. The `ans` value is not saved across restarts; it starts at 0.

## Worth knowing

- Floating-point rules apply: `0.1 + 0.2` shows `0.3` because of the twelve-digit rounding in the display, but the stored value is the usual binary approximation.
- Integer arithmetic is exact and arbitrarily long: `2**200` prints every digit, while the exponent cap keeps absurd requests out.
- Implicit multiplication is not supported. Write `2*pi`, not `2pi`, and `3*(4+1)`, not `3(4+1)`.
- Percent is the modulo operator, as in programming, not "percent of".
- There is no unit handling, no variables other than `ans`, and no programmable mode.
- The history list is not searchable.

## Some expressions to try

```
2 + 3 * 4              14
(2 + 3) * 4            20
2 ^ 10                 1024
sqrt(144) + fact(4)    36
17 // 5, 17 % 5        3 and 2 (as two separate entries)
round(pi, 4)           3.1416
ans * 2                doubles the previous result
log(1000)              3
ln(e)                  1
```

And a few that are refused, with the message you will see:

```
1 / 0                  division by zero
sqrt(-4)               bad argument for sqrt
__import__('os')       unsupported expression
"abc" * 3              only numbers are allowed
x + 1                  unknown name: x
```

## Where the code lives

Everything is in `app.py`. The `evaluate` function is independent of the window, so it is easy to reuse or to read: it is about forty lines, and the allowed operators and functions are plain dictionaries near the top of the file. If you want a function that is not on the list (say `atan`), add a line to the `FUNCS` table and it becomes available. Be aware that the table is the security boundary, so only add things that are pure maths.


## Troubleshooting

**"syntax error" for something that looks fine.** Usually implicit multiplication, a trailing operator, or a comma used as a decimal mark.

**"unknown name".** Only `pi`, `e`, `ans` and the listed functions exist. Variable names are rejected on purpose.

**"unsupported expression".** You used something outside the whitelist, such as a string or an attribute.

**History is empty after restart.** Check that your home folder is writable; if the file cannot be saved, the app carries on silently.

## Things to do next

- Implicit multiplication.
- A degrees-and-radians switch.
- Memory keys.
- Copying a result from the history with one click.

## License

MIT, see LICENSE.
