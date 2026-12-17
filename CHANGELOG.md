# Changelog

## 0.1.0 - 2026-12-17

- Expression field with on-screen keypad.
- Evaluator built on `ast` with a whitelist of operators, constants and maths functions; no use of `eval`.
- Exponent cap, length cap and friendly errors for division by zero, bad arguments and unsupported syntax.
- `ans` for the previous result, Up and Down history recall, double-click to reuse.
- Last 200 results saved in `~/.config/calcy/history.json` (`%APPDATA%\calcy` on Windows).
- Shortcuts: Enter, Up, Down, Esc, Ctrl+L, Ctrl+Q.
