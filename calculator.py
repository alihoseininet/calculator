"""alihoseini.net, a desktop scientific calculator built with Python and Tk."""

import tkinter as tk
from tkinter import font

from engine import CalculationError, MAX_EXPRESSION, checked, evaluate, format_result


APP_NAME = "alihoseini.net"
BACKGROUND = "#171f24"
CASE = "#243037"
LCD = "#d2e3bf"
LCD_INK = "#21372e"
SOFT = "#a8babd"
TEXT = "#eef5f2"
AMBER = "#f4ca7c"
MINT = "#98dfc8"
CORAL = "#f5a491"


# Each scientific key has a face, an action and optionally a shifted face/action.
SCIENCE = (
    (("x⁻¹", "^(-1)", "x!", "!"), ("nCr", "nCr(", "nPr", "nPr("),
     ("√", "sqrt(", "∛", "cbrt("), ("x²", "^2", "x³", "^3"),
     ("xʸ", "^", None, None), ("log", "log(", "10ˣ", "10^(")),
    (("sin", "sin(", "sin⁻¹", "asin("), ("cos", "cos(", "cos⁻¹", "acos("),
     ("tan", "tan(", "tan⁻¹", "atan("), ("ln", "ln(", "eˣ", "exp("),
     ("π", "π", "e", "e"), ("%", "%", None, None)),
    (("(", "(", None, None), (")", ")", None, None), (",", ",", None, None),
     ("M+", "memory_add", "M−", "memory_subtract"),
     ("MR", "Mem", "MC", "memory_clear"), ("F ↔ D", "fraction", None, None)),
)

NUMBER_ROWS = (
    ("7", "8", "9", "DEL", "AC"),
    ("4", "5", "6", "×", "÷"),
    ("1", "2", "3", "+", "−"),
    ("0", ".", "×10ˣ", "Ans", "="),
)


class Calculator:
    def __init__(self, root):
        self.root = root
        self.ans = self.memory = 0
        self.degrees = True
        self.shifted = self.as_fraction = self.just_evaluated = False
        self.has_result = False
        self.history = []
        self.history_index = 0
        self.history_draft = ""
        self.buttons = {}

        root.title(APP_NAME)
        root.configure(bg=BACKGROUND)
        root.minsize(416, 626)
        root.geometry("444x666")
        case = tk.Frame(root, bg=CASE, highlightthickness=1, highlightbackground="#52636a")
        case.pack(fill="both", expand=True, padx=13, pady=13)

        header = tk.Frame(case, bg=CASE)
        header.pack(fill="x", padx=20, pady=(13, 9))
        tk.Label(header, text=APP_NAME, font=("Segoe UI", 22, "bold"), bg=CASE, fg=TEXT).pack(side="left")
        tk.Label(header, text="Scientific", font=("Segoe UI", 10), bg=CASE, fg=SOFT).pack(side="right")

        bezel = tk.Frame(case, bg="#111a1d", padx=5, pady=5)
        bezel.pack(fill="x", padx=18, pady=(0, 12))
        screen = tk.Frame(bezel, bg=LCD, padx=12, pady=5)
        screen.pack(fill="x")
        self.indicators = tk.Label(screen, bg=LCD, fg="#37574b", font=("Segoe UI", 9, "bold"), anchor="w")
        self.indicators.pack(fill="x")
        self.expression = tk.StringVar()
        self.entry = tk.Entry(
            screen, textvariable=self.expression, bg=LCD, fg=LCD_INK, insertbackground=LCD_INK,
            selectbackground="#476d5c", selectforeground="white", bd=0, width=1,
            font=("Consolas", 16), relief="flat", validate="key",
            validatecommand=(root.register(lambda value: len(value) <= MAX_EXPRESSION), "%P"),
        )
        self.entry.pack(fill="x", ipady=3)
        self.result_font = font.Font(root=root, family="Consolas", size=27, weight="bold")
        result_row = tk.Frame(screen, bg=LCD, height=self.result_font.metrics("linespace") + 8)
        result_row.pack(fill="x")
        result_row.pack_propagate(False)
        self.result = tk.Label(result_row, text="0", bg=LCD, fg=LCD_INK, anchor="e", width=1,
                               font=self.result_font, pady=2)
        self.result.pack(fill="both", expand=True)
        self.result.bind("<Configure>", lambda _: self.fit_result())

        controls = self.make_grid(case, 4)
        self.make_button(controls, 0, 0, "Shift", self.toggle_shift, foreground=AMBER)
        self.make_button(controls, 0, 1, "DEG", self.toggle_angle, foreground=MINT)
        self.make_button(controls, 0, 2, "↑", lambda: self.recall(-1))
        self.make_button(controls, 0, 3, "↓", lambda: self.recall(1))

        scientific = self.make_grid(case, 6, pad=(3, 11))
        for row, keys in enumerate(SCIENCE):
            for col, (label, action, alternate, shifted_action) in enumerate(keys):
                group = tk.Frame(scientific, bg=CASE)
                group.grid(row=row, column=col, sticky="nsew", padx=2, pady=(0, 3))
                tk.Label(group, text=alternate or "", font=("Segoe UI", 8),
                         bg=CASE, fg=AMBER).pack(fill="x")
                button = self.make_button(
                    group, None, None, label, lambda a=action, s=shifted_action: self.press(a, s),
                )
                button.pack(fill="both", expand=True)

        footer = tk.Label(case, text="Enter  Calculate     •     Esc  Clear     •     ↑ ↓  History",
                          bg=CASE, fg=SOFT, font=("Segoe UI", 9))
        footer.pack(side="bottom", pady=(5, 6))
        numeric = self.make_grid(case, 5, expand=True)
        special = {"DEL": "delete", "AC": "clear", "=": "equals", "×10ˣ": "×10^"}
        for row, keys in enumerate(NUMBER_ROWS):
            numeric.rowconfigure(row, weight=1, uniform="numeric")
            for col, label in enumerate(keys):
                operator_key = label in ("×", "÷", "+", "−")
                background = MINT if label == "=" else "#344c54" if operator_key else "#344249"
                foreground = BACKGROUND if label == "=" else CORAL if label in ("AC", "DEL") else TEXT
                size = 14 if label in ("AC", "DEL", "Ans", "×10ˣ") else 20
                action = special.get(label, label)
                self.make_button(numeric, row, col, label, lambda a=action: self.press(a),
                                 background=background, foreground=foreground, size=size)

        self.refresh_indicators()
        self.entry.bind("<KeyPress>", self.handle_entry_key)
        self.entry.bind("<<Paste>>", self.prepare_paste)
        root.bind("<Return>", lambda _: self.run_shortcut("equals"))
        root.bind("<KP_Enter>", lambda _: self.run_shortcut("equals"))
        root.bind("<Escape>", lambda _: self.run_shortcut("clear"))
        root.bind("<Up>", lambda _: self.recall(-1))
        root.bind("<Down>", lambda _: self.recall(1))
        self.entry.focus_set()

    @staticmethod
    def make_grid(parent, columns, pad=(0, 0), expand=False):
        group = tk.Frame(parent, bg=CASE)
        group.pack(fill="both" if expand else "x", expand=expand, padx=18, pady=pad)
        for column in range(columns):
            group.columnconfigure(column, weight=1, uniform="keys")
        return group

    def make_button(self, parent, row, col, label, command, *,
                    background="#303e46", foreground=TEXT, size=11):
        button = tk.Button(
            parent, text=label, command=command, bg=background, fg=foreground,
            activebackground="#c1ebdd", activeforeground=BACKGROUND, width=1,
            font=("Segoe UI", size, "bold"), relief="flat", bd=0, padx=0, pady=2,
            highlightthickness=1, highlightcolor=MINT, highlightbackground="#1c252a",
            takefocus=True, cursor="hand2",
        )
        self.buttons[label] = button
        if row is not None:
            button.grid(row=row, column=col, sticky="nsew", padx=2, pady=2)
        return button

    def refresh_indicators(self):
        mode = "DEG" if self.degrees else "RAD"
        self.indicators.configure(text="    ".join(filter(None, (
            mode, "SHIFT" if self.shifted else "", "M" if self.memory else "",
            "FRAC" if self.as_fraction else "",
        ))))
        self.buttons["DEG"].configure(text=mode)
        self.buttons["Shift"].configure(bg=AMBER if self.shifted else "#303e46",
                                        fg=BACKGROUND if self.shifted else AMBER)

    def toggle_shift(self):
        self.shifted = not self.shifted
        self.refresh_indicators()
        self.entry.focus_set()

    def toggle_angle(self):
        self.degrees = not self.degrees
        self.refresh_indicators()
        self.entry.focus_set()

    def fit_result(self):
        available = self.result.winfo_width() - 6
        if available < 1:
            return
        result = self.result.cget("text")
        size = self.result_font.cget("size")
        measured = self.result_font.measure(result)
        next_size = max(10, min(27, int(size * available / max(measured, 1))))
        if next_size != size:
            self.result_font.configure(size=next_size)

    def show(self, text, error=False):
        self.result.configure(text=text, fg="#812f24" if error else LCD_INK)
        self.fit_result()

    def read_expression(self):
        return evaluate(self.expression.get(), degrees=self.degrees, ans=self.ans, memory=self.memory)

    def calculate(self):
        expression = self.expression.get().strip()
        if not expression or self.just_evaluated:
            return
        self.ans = self.read_expression()
        self.just_evaluated = self.has_result = True
        if not self.history or self.history[-1] != expression:
            self.history.append(expression)
            self.history = self.history[-50:]
        self.history_index = len(self.history)
        self.show(format_result(self.ans, self.as_fraction))

    def recall(self, direction):
        if not self.history:
            return "break"
        if self.history_index == len(self.history):
            if direction > 0:
                return "break"
            self.history_draft = "" if self.just_evaluated else self.expression.get()
        self.history_index = max(0, min(len(self.history), self.history_index + direction))
        expression = (self.history_draft if self.history_index == len(self.history)
                      else self.history[self.history_index])
        self.set_expression(expression)
        self.entry.focus_set()
        return "break"

    def set_expression(self, text):
        self.expression.set(text)
        self.entry.icursor("end")
        self.just_evaluated = False

    def insert(self, text):
        if self.just_evaluated:
            chain = text.startswith(("+", "−", "-", "×", "*", "÷", "/", "^", "!", "%"))
            self.set_expression("Ans" if chain else "")
        if self.entry.selection_present():
            self.entry.delete("sel.first", "sel.last")
        self.entry.insert("insert", text)

    def delete(self):
        self.just_evaluated = False
        if self.entry.selection_present():
            self.entry.delete("sel.first", "sel.last")
        else:
            cursor = self.entry.index("insert")
            if cursor:
                self.entry.delete(cursor - 1, cursor)

    def press(self, action, shifted_action=None):
        if self.shifted and shifted_action:
            action = shifted_action
        self.shifted = False
        try:
            if action == "equals":
                self.calculate()
            elif action == "clear":
                self.set_expression("")
                self.has_result = False
                self.history_index = len(self.history)
                self.show("0")
            elif action == "delete":
                self.delete()
            elif action == "fraction":
                self.as_fraction = not self.as_fraction
                if self.has_result:
                    self.show(format_result(self.ans, self.as_fraction))
            elif action == "memory_clear":
                self.memory = 0
            elif action in ("memory_add", "memory_subtract"):
                value = self.ans if self.just_evaluated else self.read_expression()
                self.memory = checked(self.memory + (value if action == "memory_add" else -value))
            else:
                self.insert(action)
        except (CalculationError, OverflowError) as error:
            self.has_result = False
            self.show(str(error) if isinstance(error, CalculationError) else "Number out of range", error=True)
        self.refresh_indicators()
        self.entry.focus_set()

    def run_shortcut(self, action):
        self.press(action)
        return "break"

    def handle_entry_key(self, event):
        if event.char == "=":
            return self.run_shortcut("equals")
        if self.just_evaluated and event.char and event.char.isprintable():
            self.insert(event.char)
            return "break"
        if event.keysym in ("Left", "Right", "Home", "End", "BackSpace", "Delete"):
            self.just_evaluated = False
        return None

    def prepare_paste(self, _):
        if self.just_evaluated:
            self.set_expression("")


def main():
    root = tk.Tk()
    Calculator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
