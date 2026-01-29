import ast
import tkinter as tk
from tkinter import ttk


class SafeEvaluator:
    """
    Evaluate basic math expressions safely (no eval).

    Supported:
    - Numbers (ints/floats)
    - Parentheses
    - +, -, *, /, **
    - Unary +/-
    """

    def evaluate(self, expr: str) -> float:
        expr = expr.strip()
        if not expr:
            raise ValueError("Empty expression")

        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError as e:
            raise ValueError("Invalid expression") from e

        return float(self._eval_node(tree))

    def _eval_node(self, node):
        if isinstance(node, ast.Expression):
            return self._eval_node(node.body)

        # Numbers (py3.8+ uses Constant)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Unsupported constant")

        # Back-compat (older ASTs)
        if isinstance(node, ast.Num):  # pragma: no cover
            return node.n

        if isinstance(node, ast.UnaryOp):
            operand = self._eval_node(node.operand)
            if isinstance(node.op, ast.UAdd):
                return +operand
            if isinstance(node.op, ast.USub):
                return -operand
            raise ValueError("Unsupported unary operator")

        if isinstance(node, ast.BinOp):
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)

            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("Division by zero")
                return left / right
            if isinstance(node.op, ast.Pow):
                return left**right

            raise ValueError("Unsupported operator")

        # Disallow everything else: names, calls, attributes, subscripts, etc.
        raise ValueError("Unsupported expression")


class CalculatorApp(ttk.Frame):
    def __init__(self, master: tk.Tk):
        super().__init__(master, padding=14)
        self.master = master
        self.evaluator = SafeEvaluator()

        self.expr_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="Ready")

        self._build_ui()
        self._bind_keys()

    def _build_ui(self) -> None:
        self.master.title("Calculator")
        self.master.minsize(340, 480)
        self.master.resizable(False, False)

        style = ttk.Style(self.master)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Display.TEntry", font=("Segoe UI", 22))
        style.configure("Status.TLabel", font=("Segoe UI", 10))
        style.configure("Calc.TButton", font=("Segoe UI", 14), padding=(10, 10))
        style.configure("Op.TButton", font=("Segoe UI", 14, "bold"), padding=(10, 10))
        style.configure("Danger.TButton", font=("Segoe UI", 12, "bold"), padding=(10, 10))

        self.grid(row=0, column=0, sticky="nsew")

        display = ttk.Entry(
            self,
            textvariable=self.expr_var,
            style="Display.TEntry",
            justify="right",
        )
        display.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 8))
        display.focus_set()

        status = ttk.Label(self, textvariable=self.status_var, style="Status.TLabel")
        status.grid(row=1, column=0, columnspan=4, sticky="w", pady=(0, 10))

        for c in range(4):
            self.columnconfigure(c, weight=1, uniform="col")

        # Buttons layout
        buttons = [
            ("C", self.clear, "Danger.TButton"),
            ("⌫", self.backspace, "Danger.TButton"),
            ("(", lambda: self.insert("("), "Op.TButton"),
            (")", lambda: self.insert(")"), "Op.TButton"),
            ("7", lambda: self.insert("7"), "Calc.TButton"),
            ("8", lambda: self.insert("8"), "Calc.TButton"),
            ("9", lambda: self.insert("9"), "Calc.TButton"),
            ("/", lambda: self.insert("/"), "Op.TButton"),
            ("4", lambda: self.insert("4"), "Calc.TButton"),
            ("5", lambda: self.insert("5"), "Calc.TButton"),
            ("6", lambda: self.insert("6"), "Calc.TButton"),
            ("*", lambda: self.insert("*"), "Op.TButton"),
            ("1", lambda: self.insert("1"), "Calc.TButton"),
            ("2", lambda: self.insert("2"), "Calc.TButton"),
            ("3", lambda: self.insert("3"), "Calc.TButton"),
            ("-", lambda: self.insert("-"), "Op.TButton"),
            ("0", lambda: self.insert("0"), "Calc.TButton"),
            (".", lambda: self.insert("."), "Calc.TButton"),
            ("^", lambda: self.insert("**"), "Op.TButton"),
            ("+", lambda: self.insert("+"), "Op.TButton"),
        ]

        start_row = 2
        for i, (text, cmd, st) in enumerate(buttons):
            r = start_row + (i // 4)
            c = i % 4
            b = ttk.Button(self, text=text, command=cmd, style=st)
            b.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)

        eq = ttk.Button(self, text="=", command=self.calculate, style="Op.TButton")
        eq.grid(row=start_row + 5, column=0, columnspan=4, sticky="nsew", padx=4, pady=(8, 0))

    def _bind_keys(self) -> None:
        self.master.bind("<Return>", lambda _e: self.calculate())
        self.master.bind("<KP_Enter>", lambda _e: self.calculate())
        self.master.bind("<Escape>", lambda _e: self.clear())
        self.master.bind("<BackSpace>", lambda _e: self.backspace())

        # Basic input keys
        for ch in "0123456789.+-*/()":
            self.master.bind(ch, lambda e, c=ch: self.insert(c))

        # Power: allow caret to mean exponent
        self.master.bind("^", lambda _e: self.insert("**"))

    def _set_status(self, msg: str) -> None:
        self.status_var.set(msg)

    def insert(self, s: str) -> None:
        self._set_status("Ready")
        self.expr_var.set(self.expr_var.get() + s)

    def clear(self) -> None:
        self.expr_var.set("")
        self._set_status("Ready")

    def backspace(self) -> None:
        self._set_status("Ready")
        current = self.expr_var.get()
        if current.endswith("**"):
            self.expr_var.set(current[:-2])
        else:
            self.expr_var.set(current[:-1])

    def calculate(self) -> None:
        expr = self.expr_var.get()
        try:
            result = self.evaluator.evaluate(expr)
            # Keep integers clean (e.g., 2.0 -> 2)
            if result.is_integer():
                out = str(int(result))
            else:
                out = str(result)
            self.expr_var.set(out)
            self._set_status("OK")
        except Exception as e:
            self._set_status(f"Error: {e}")


def main() -> None:
    root = tk.Tk()
    CalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
