import math
import tkinter as tk
import unittest
from fractions import Fraction

from calculator import Calculator
from engine import CalculationError, evaluate, format_result


class ArithmeticTests(unittest.TestCase):
    def test_precedence_and_grouping(self):
        for expression, expected in {
            "2+3×4": 14, "(2+3)*4": 20, "2^3^2": 512, "-2^2": -4,
            "(-2)^2": 4, "2^-3": Fraction(1, 8), "18÷3÷2": 3,
        }.items():
            with self.subTest(expression=expression):
                self.assertEqual(evaluate(expression), expected)

    def test_local_digits(self):
        self.assertEqual(evaluate("۲٫۵ × ٤ − ۱"), 9)

    def test_scientific_notation(self):
        self.assertAlmostEqual(evaluate("1.2e-3+4×10^(-3)"), 0.0052)

    def test_exact_fractions(self):
        result = evaluate("1/3+1/6")
        self.assertEqual(result, Fraction(1, 2))
        self.assertEqual(format_result(result, as_fraction=True), "1/2")
        self.assertEqual(format_result(result), "0.5")

    def test_postfix_operations(self):
        self.assertEqual(evaluate("10÷50%"), 20)
        self.assertEqual(evaluate("200×15%"), 30)
        self.assertEqual(evaluate("2^3!"), 64)
        self.assertEqual(evaluate("0!"), 1)

    def test_combinatorics(self):
        self.assertEqual(evaluate("nCr(8,3)+nPr(5,2)"), 76)
        self.assertEqual(evaluate("nCr(1000000000,999999999)"), 1000000000)

    def test_roots_and_logs(self):
        self.assertAlmostEqual(evaluate("sqrt(81)+cbrt(-8)+log(100)+ln(e)"), 10)

    def test_trigonometry_in_degrees(self):
        self.assertAlmostEqual(evaluate("sin(30)+cos(60)+tan(45)"), 2)
        self.assertAlmostEqual(evaluate("asin(0.5)"), 30)

    def test_trigonometry_in_radians(self):
        self.assertAlmostEqual(evaluate("sin(π/2)"), math.sin(math.radians(math.pi / 2)))
        self.assertAlmostEqual(evaluate("sin(π/2)", degrees=False), 1)
        self.assertAlmostEqual(evaluate("atan(1)", degrees=False), math.pi / 4)

    def test_answer_and_memory(self):
        self.assertEqual(evaluate("Ans+Mem", ans=Fraction(1, 3), memory=2), Fraction(7, 3))

    def test_malformed_expressions(self):
        for expression in ("", "sin(", "2+*3", "1.2.3", "3 4", "nCr(3)", "(2+3", "__import__('os')", "2**3"):
            with self.subTest(expression=expression), self.assertRaises(CalculationError):
                evaluate(expression)

    def test_domain_errors(self):
        for expression in ("2/0", "sqrt(-1)", "log(0)", "tan(90)", "tan(270)", "nCr(2,3)", "(-1)!"):
            with self.subTest(expression=expression), self.assertRaises(CalculationError):
                evaluate(expression)

    def test_out_of_range(self):
        for expression in ("10^10000000", "171!", "1e400", "9" * 257):
            with self.subTest(expression=expression), self.assertRaises(CalculationError):
                evaluate(expression)


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = Calculator(self.root)
        self.root.update()

    def click(self, *buttons):
        for button in buttons:
            self.app.buttons[button].invoke()
        self.root.update()

    def display(self):
        return self.app.result.cget("text")

    def test_numeric_keys_and_chaining(self):
        self.click("7", "×", "8", "=")
        self.assertEqual(self.display(), "56")
        self.click("+", "9", "=")
        self.assertEqual(self.display(), "65")
        self.click("3", "=")
        self.assertEqual(self.display(), "3")

    def test_shift_and_angle_mode(self):
        self.click("Shift", "sin", ".", "5", ")", "=")
        self.assertEqual(self.display(), "30")
        self.assertFalse(self.app.shifted)
        self.click("AC", "DEG", "sin", "π", "÷", "2", ")", "=")
        self.assertEqual(self.display(), "1")
        self.assertIn("RAD", self.app.indicators.cget("text"))

    def test_memory_add_subtract_recall_and_clear(self):
        self.click("8", "M+", "AC", "3", "Shift", "M+", "AC", "MR", "=")
        self.assertEqual(self.display(), "5")
        self.click("Shift", "MR", "AC", "MR", "=")
        self.assertEqual(self.display(), "0")

    def test_fraction_and_answer_preserve_precision(self):
        self.click("1", "÷", "3", "=", "F ↔ D")
        self.assertEqual(self.display(), "1/3")
        self.click("×", "3", "=")
        self.assertEqual(self.display(), "1")

    def test_history_restores_draft(self):
        self.click("2", "+", "3", "=", "AC", "9", "↑")
        self.assertEqual(self.app.expression.get(), "2+3")
        self.click("↓")
        self.assertEqual(self.app.expression.get(), "9")

    def test_delete_and_recover_from_error(self):
        self.click("8", "÷", "0", "=")
        self.assertEqual(self.display(), "Cannot divide by zero")
        self.click("DEL", "2", "=")
        self.assertEqual(self.display(), "4")

    def test_keyboard_shortcuts(self):
        self.app.entry.focus_force()
        self.root.update()
        for key in ("2", "plus", "3", "Return"):
            self.app.entry.event_generate("<KeyPress>", keysym=key)
        self.assertEqual(self.display(), "5")
        self.app.entry.event_generate("<KeyPress>", keysym="Escape")
        self.assertEqual(self.app.expression.get(), "")
        self.app.entry.event_generate("<KeyPress>", keysym="Up")
        self.assertEqual(self.app.expression.get(), "2+3")

    def test_all_keys_visible_at_minimum_size(self):
        self.root.geometry("416x626")
        self.root.update()
        case = self.root.winfo_children()[0]
        footer = next(widget for widget in case.winfo_children() if isinstance(widget, tk.Label))
        self.assertTrue(footer.winfo_viewable())
        for label, button in self.app.buttons.items():
            with self.subTest(label=label):
                self.assertTrue(button.winfo_viewable())
                self.assertLessEqual(button.winfo_rooty() + button.winfo_height(), footer.winfo_rooty())
                self.assertGreaterEqual(button.winfo_height(), 20)


if __name__ == "__main__":
    unittest.main()
