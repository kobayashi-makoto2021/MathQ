"""中1・一次方程式。係数の範囲と途中式は doc/07_型の仕様_中1一次方程式.md。

各生成器は、係数を無作為に選んで1問を返す。条件に合わない係数なら None を返す。
"""
from fractions import Fraction
from math import gcd, lcm
from random import Random

from .expr import DIGITS, join_terms as _sum
from .model import Problem, Step

PREFIX = "calc.j1.linear_eq."


def _tenths(n: int) -> str:
    """0.1 を単位とする数を小数で書く。"""
    n = abs(n)
    return f"{n // 10}.{n % 10}" if n % 10 else str(n // 10)


def _solve(a: int, b: int, c: int, d: int, first: Step) -> list[Step]:
    """ax+b=cx+d の形になった行 first から、答えまでの行を作る。"""
    k, r = a - c, d - b
    steps = [first]
    moved = [f"${_sum(t)}$" for t in ((b, ""), (c, "x")) if t[0]]
    steps.append(Step(_sum((a, "x"), (-c, "x")), _sum((d, ""), (-b, "")),
                      "と".join(moved) + "を移項する", ("transpose",) * len(moved)))
    steps.append(Step(_sum((k, "x")), str(r), "", ("combine",) * len(moved)))
    if k != 1:
        ops = ("divide", "divide_two_digits") if abs(k) >= 10 else ("divide",)
        steps.append(Step("x", str(r // k), f"両辺を${k}$でわる", ops))
    return steps


def _problem(name: str, steps: list[Step], x: int) -> Problem:
    return Problem(PREFIX + name, tuple(steps), (Fraction(x),))


def _line(a, b, c, d, note="", ops=()) -> Step:
    return Step(_sum((a, "x"), (b, "")), _sum((c, "x"), (d, "")), note, ops)


def one_step(rng: Random) -> Problem | None:
    x, b = rng.choice(DIGITS), rng.choice(DIGITS)
    d = x + b
    if d == 0:
        return None
    return _problem("one_step", _solve(1, b, 0, d, _line(1, b, 0, d)), x)


def two_step(rng: Random) -> Problem | None:
    x, a, b = (rng.choice(DIGITS) for _ in range(3))
    d = a * x + b
    if abs(a) == 1 or d == 0:
        return None
    return _problem("two_step", _solve(a, b, 0, d, _line(a, b, 0, d)), x)


def both_sides(rng: Random) -> Problem | None:
    x, a, b, c = (rng.choice(DIGITS) for _ in range(4))
    d = (a - c) * x + b
    if not 1 <= abs(a - c) <= 9 or not 1 <= abs(d) <= 20:
        return None
    return _problem("both_sides", _solve(a, b, c, d, _line(a, b, c, d)), x)


def paren(rng: Random) -> Problem | None:
    x, a, b, c = (rng.choice(DIGITS) for _ in range(4))
    d = a * (x + b) - c * x
    if abs(a) == 1 or not 1 <= abs(a - c) <= 9 or not 1 <= abs(d) <= 20:
        return None
    first = Step(f"{a}({_sum((1, 'x'), (b, ''))})", _sum((c, "x"), (d, "")))
    second = _line(a, a * b, c, d, "かっこをはずす", ("expand",))
    return _problem("paren", [first] + _solve(a, a * b, c, d, second), x)


def decimal(rng: Random) -> Problem | None:
    x, b = rng.choice(DIGITS), rng.choice(DIGITS)
    a, c = rng.randint(1, 9), rng.randint(0, 9)
    d = (a - c) * x + b
    if a == c or not 1 <= abs(d) <= 30:
        return None
    lhs = _sum((a, "x"), (b, ""), fmt=_tenths)
    rhs = _sum((c, "x"), (d, ""), fmt=_tenths)
    times = Step(rf"({lhs})\times 10", (f"({rhs})" if c else rhs) + r"\times 10",
                 "両辺に$10$をかける", ("scale_decimal",))
    return _problem("decimal", [Step(lhs, rhs), times] + _solve(a, b, c, d, _line(a, b, c, d)), x)


def fraction(rng: Random) -> Problem | None:
    x, b = rng.choice(DIGITS), rng.choice(DIGITS)
    m, n = rng.randint(2, 6), rng.randint(2, 6)
    a, c = rng.randint(1, 5), rng.randint(1, 5)
    if m == n or (a * x + b) * n % m:
        return None
    d = (a * x + b) * n // m - c * x
    p, q = lcm(m, n) // m, lcm(m, n) // n
    if (not 1 <= abs(d) <= 9 or not 1 <= abs(p * a - q * c) <= 9
            or gcd(a, b, m) > 1 or gcd(c, d, n) > 1):
        return None
    left, right = _sum((a, "x"), (b, "")), _sum((c, "x"), (d, ""))
    lhs, rhs = rf"\frac{{{left}}}{{{m}}}", rf"\frac{{{right}}}{{{n}}}"
    size = lcm(m, n)
    steps = [
        Step(lhs, rhs),
        Step(rf"{lhs}\times {size}", rf"{rhs}\times {size}", f"両辺に${size}$をかける", ("clear_fraction",)),
        Step(f"{p}({left})" if p > 1 else left, f"{q}({right})" if q > 1 else right, "約分する"),
    ]
    opened = _line(p * a, p * b, q * c, q * d, "かっこをはずす", ("expand",) * ((p > 1) + (q > 1)))
    return _problem("fraction", steps + _solve(p * a, p * b, q * c, q * d, opened), x)
