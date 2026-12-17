#!/usr/bin/env python3
"""calcy - a calculator with history and a safe, ast-based evaluator."""
import ast
import json
import math
import operator
import os
import sys
import tkinter as tk

NAME = "calcy"
MAX_HISTORY = 200
MAX_EXPONENT = 10000

BIN_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
           ast.Pow: operator.pow}
UN_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
FUNCS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "ln": math.log,
         "log": math.log10, "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil,
         "exp": math.exp, "fact": math.factorial}
CONSTS = {"pi": math.pi, "e": math.e}


class CalcError(Exception):
    pass


def evaluate(expr, last=0):
    """Evaluate an arithmetic expression without eval(). Raises CalcError on anything else."""
    expr = expr.strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    if not expr:
        raise CalcError("empty expression")
    if len(expr) > 200:
        raise CalcError("expression too long")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise CalcError("syntax error")
    return _walk(tree.body, last)


def _walk(node, last):
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise CalcError("only numbers are allowed")
    if isinstance(node, ast.Name):
        if node.id == "ans":
            return last
        if node.id in CONSTS:
            return CONSTS[node.id]
        raise CalcError("unknown name: " + node.id)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UN_OPS:
        return UN_OPS[type(node.op)](_walk(node.operand, last))
    if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
        a, b = _walk(node.left, last), _walk(node.right, last)
        if isinstance(node.op, ast.Pow) and abs(b) > MAX_EXPONENT:
            raise CalcError("exponent too large")
        try:
            return BIN_OPS[type(node.op)](a, b)
        except ZeroDivisionError:
            raise CalcError("division by zero")
        except OverflowError:
            raise CalcError("number too large")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS \
            and not node.keywords and 1 <= len(node.args) <= 2:
        args = [_walk(a, last) for a in node.args]
        try:
            return FUNCS[node.func.id](*args)
        except (ValueError, TypeError, OverflowError):
            raise CalcError("bad argument for " + node.func.id)
    raise CalcError("unsupported expression")


def format_number(x):
    if isinstance(x, complex):
        raise CalcError("result is complex")
    if isinstance(x, float):
        if x != x or x in (float("inf"), float("-inf")):
            raise CalcError("result is not finite")
        if x == int(x) and abs(x) < 1e15:
            return str(int(x))
        return "%.12g" % x
    return str(x)


def config_dir():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, NAME)
    os.makedirs(path, exist_ok=True)
    return path


class Calcy:
    def __init__(self, root):
        self.root = root
        root.title("calcy")
        root.geometry("460x420")
        root.minsize(380, 340)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.history = self.load()
        self.last = 0
        self.hist_pos = None

        self.entry = tk.Entry(root, font=("Courier", 22), justify="right")
        self.entry.pack(fill="x", padx=12, pady=(12, 4))
        self.entry.bind("<Return>", lambda e: self.calculate())
        self.entry.bind("<Up>", lambda e: self.recall(-1))
        self.entry.bind("<Down>", lambda e: self.recall(1))
        self.result = tk.StringVar()
        self.res_lbl = tk.Label(root, textvariable=self.result, font=("Courier", 16), anchor="e")
        self.res_lbl.pack(fill="x", padx=14)

        pad = tk.Frame(root)
        pad.pack(padx=12, pady=6)
        rows = ["7 8 9 / (", "4 5 6 * )", "1 2 3 - ^", "0 . % + ="]
        for r, line in enumerate(rows):
            for c, key in enumerate(line.split()):
                cmd = self.calculate if key == "=" else (lambda k=key: self.insert(k))
                tk.Button(pad, text=key, width=5, command=cmd).grid(row=r, column=c, padx=1, pady=1)
        tk.Button(pad, text="C", width=5, command=self.clear).grid(row=0, column=5, padx=(6, 1))
        tk.Button(pad, text="Del", width=5, command=lambda: self.entry.delete(len(self.entry.get()) - 1, "end")
                  ).grid(row=1, column=5, padx=(6, 1))
        tk.Button(pad, text="ans", width=5, command=lambda: self.insert("ans")).grid(row=2, column=5, padx=(6, 1))

        head = tk.Frame(root)
        head.pack(fill="x", padx=12)
        tk.Label(head, text="History (double-click to reuse)").pack(side="left")
        tk.Button(head, text="Clear history (Ctrl+L)", command=self.clear_history).pack(side="right")
        self.lb = tk.Listbox(root, height=6, font=("Courier", 11), activestyle="none")
        self.lb.pack(fill="both", expand=True, padx=12, pady=(2, 12))
        self.lb.bind("<Double-1>", self.reuse)

        root.bind("<Escape>", lambda e: self.clear())
        root.bind("<Control-l>", lambda e: self.clear_history())
        root.bind("<Control-q>", lambda e: self.quit())
        self.refresh_history()
        self.entry.focus_set()

    def insert(self, s):
        self.entry.insert("insert", s)
        self.entry.focus_set()

    def clear(self):
        self.entry.delete(0, "end")
        self.result.set("")
        self.hist_pos = None

    def calculate(self):
        expr = self.entry.get()
        try:
            text = format_number(evaluate(expr, self.last))
        except CalcError as exc:
            self.res_lbl.config(fg="#c0392b")
            self.result.set("Error: %s" % exc)
            return
        except Exception:  # never let odd input kill the window
            self.res_lbl.config(fg="#c0392b")
            self.result.set("Error: could not evaluate")
            return
        self.res_lbl.config(fg="#1e7a3c")
        self.result.set("= " + text)
        self.last = float(text) if "." in text or "e" in text else int(text)
        self.history.append({"expr": expr.strip(), "result": text})
        self.history = self.history[-MAX_HISTORY:]
        self.hist_pos = None
        self.save()
        self.refresh_history()

    def recall(self, step):
        if not self.history:
            return "break"
        if self.hist_pos is None:
            self.hist_pos = len(self.history)
        self.hist_pos = max(0, min(len(self.history), self.hist_pos + step))
        self.entry.delete(0, "end")
        if self.hist_pos < len(self.history):
            self.entry.insert(0, self.history[self.hist_pos]["expr"])
        return "break"

    def refresh_history(self):
        self.lb.delete(0, "end")
        for h in reversed(self.history):
            self.lb.insert("end", "%s = %s" % (h["expr"], h["result"]))

    def reuse(self, _e):
        sel = self.lb.curselection()
        if sel:
            h = self.history[len(self.history) - 1 - sel[0]]
            self.entry.delete(0, "end")
            self.entry.insert(0, h["expr"])
            self.entry.focus_set()

    def clear_history(self):
        self.history = []
        self.save()
        self.refresh_history()

    def path(self):
        return os.path.join(config_dir(), "history.json")

    def load(self):
        try:
            with open(self.path(), "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return [{"expr": str(h["expr"]), "result": str(h["result"])}
                    for h in data.get("history", [])][-MAX_HISTORY:]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return []

    def save(self):
        try:
            with open(self.path(), "w", encoding="utf-8") as fh:
                json.dump({"history": self.history}, fh, indent=2)
        except OSError:
            pass

    def quit(self):
        self.save()
        self.root.destroy()


def main(_autoclose_ms=None):
    root = tk.Tk()
    Calcy(root)
    if _autoclose_ms:
        root.after(_autoclose_ms, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
