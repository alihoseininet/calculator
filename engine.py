"""Expression parser and real-number arithmetic for the scientific calculator."""

import math
import operator
import re
from fractions import Fraction


MAX_EXPRESSION = 256
TOKEN = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[a-zA-Z]+|[+*/^%!,()\-]")
SYMBOLS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩×÷−٫", "01234567890123456789*/-.")
class CalculationError(ValueError):
    """An error that can be shown directly on the calculator display."""


def checked(value):
    if isinstance(value, complex):
        raise CalculationError("Domain error")
    if not math.isfinite(value):
        raise CalculationError("Number out of range")
    return value


def divide(left, right):
    if isinstance(left, (int, Fraction)) and isinstance(right, (int, Fraction)):
        return Fraction(left) / right
    return left / right


def power(base, exponent):
    if isinstance(base, (int, Fraction)) and int(exponent) == exponent and abs(exponent) <= 1024:
        return Fraction(base) ** int(exponent)
    return math.pow(base, exponent)


BINARY = {
    "+": (10, 11, operator.add), "-": (10, 11, operator.sub),
    "*": (20, 21, operator.mul), "/": (20, 21, divide),
    "^": (40, 40, power),
}


def whole(value):
    if value < 0 or int(value) != value:
        raise CalculationError("Use nonnegative integers")
    return int(value)


def factorial(value):
    value = whole(value)
    if value > 170:
        raise CalculationError("Number out of range")
    return math.factorial(value)


def count(function, n, r):
    n, r = whole(n), whole(r)
    if r > n:
        raise CalculationError("Require r ≤ n")
    # Symmetry keeps combinations near either edge cheap.
    steps = min(r, n - r) if function is math.comb else r
    if steps > 1024:
        raise CalculationError("Number out of range")
    return function(n, r)


def tangent(radians):
    angle = math.remainder(radians, math.pi)
    if abs(angle) == math.pi / 2:
        raise CalculationError("Domain error")
    return math.tan(angle)


def tokenize(expression):
    expression = expression.translate(SYMBOLS).replace("π", "pi")
    position = 0
    while position < len(expression):
        if expression[position].isspace():
            position += 1
            continue
        token = TOKEN.match(expression, position)
        if token is None:
            raise CalculationError("Invalid character")
        yield token.group().lower()
        position = token.end()
    yield ""


class Expression:
    def __init__(self, expression, degrees, ans, memory):
        self.tokens = iter(tokenize(expression))
        self.token = next(self.tokens)
        self.constants = {"pi": math.pi, "e": math.e, "ans": ans, "mem": memory}
        to_radians = math.radians if degrees else float
        from_radians = math.degrees if degrees else float
        self.functions = {
            "sin": lambda x: math.sin(to_radians(x)),
            "cos": lambda x: math.cos(to_radians(x)),
            "tan": lambda x: tangent(to_radians(x)),
            "asin": lambda x: from_radians(math.asin(x)),
            "acos": lambda x: from_radians(math.acos(x)),
            "atan": lambda x: from_radians(math.atan(x)),
            "sqrt": math.sqrt, "cbrt": math.cbrt,
            "log": math.log10, "ln": math.log, "exp": math.exp, "abs": abs,
            "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
            "ncr": lambda n, r: count(math.comb, n, r),
            "npr": lambda n, r: count(math.perm, n, r),
        }

    def take(self):
        current = self.token
        if not current:
            raise CalculationError("Incomplete expression")
        self.token = next(self.tokens)
        return current

    def expect(self, token):
        if self.token != token:
            raise CalculationError(f"Expected {token}")
        self.take()

    def atom(self):
        token = self.take()
        if token in ("+", "-"):
            operand = self.parse(30)
            return -operand if token == "-" else operand
        if token == "(":
            value = self.parse()
            self.expect(")")
            return value
        if token[0].isdigit() or token.startswith("."):
            return float(token) if "." in token or "e" in token else int(token)
        if token in self.constants:
            return self.constants[token]
        if token not in self.functions:
            raise CalculationError("Unknown function or value")
        self.expect("(")
        arguments = [self.parse()]
        if self.token == ",":
            self.take()
            arguments.append(self.parse())
        self.expect(")")
        expected = 2 if token in ("ncr", "npr") else 1
        if len(arguments) != expected:
            raise CalculationError(f"Expected {expected} argument(s)")
        return self.functions[token](*arguments)

    def parse(self, minimum=0):
        left = checked(self.atom())
        while self.token:
            if self.token in ("!", "%") and minimum <= 50:
                left = checked(factorial(left) if self.take() == "!" else divide(left, 100))
                continue
            if self.token not in BINARY:
                break
            precedence, right_precedence, operation = BINARY[self.token]
            if precedence < minimum:
                break
            self.take()
            left = checked(operation(left, self.parse(right_precedence)))
        return left


def evaluate(expression, *, degrees=True, ans=0, memory=0):
    if len(expression) > MAX_EXPRESSION:
        raise CalculationError("Expression is too long")
    try:
        parser = Expression(expression, degrees, ans, memory)
        value = parser.parse()
        if parser.token:
            raise CalculationError("Check operators and brackets")
        return value
    except CalculationError:
        raise
    except ZeroDivisionError as error:
        raise CalculationError("Cannot divide by zero") from error
    except OverflowError as error:
        raise CalculationError("Number out of range") from error
    except ValueError as error:
        raise CalculationError("Domain error") from error


def format_result(value, as_fraction=False):
    if as_fraction:
        fraction = value if isinstance(value, Fraction) else Fraction(value).limit_denominator(100_000)
        if fraction.denominator != 1 and len(str(fraction)) <= 25:
            return str(fraction)
    if not value:
        return "0"
    if isinstance(value, (int, Fraction)) and int(value) == value and abs(value) < 10**14:
        return str(int(value))
    return format(float(value), ".13g")
