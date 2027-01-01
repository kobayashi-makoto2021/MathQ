"""中1・正負の数。数の範囲と途中式は doc/11_型の仕様_中1正負の数.md。

計算の問題なので、先頭の行は lhs に問題の式、続く行は rhs に等しい式を置く。
"""
from fractions import Fraction
from math import gcd, lcm, prod
from random import Random

from .expr import DIGITS, frac as _frac
from .linear_eq import _tenths
from .model import Problem, Step

PREFIX = "calc.j1.signed_num."
TIMES, DIV = r"\times ", r"\div "
_BIG = [n for n in DIGITS if abs(n) > 1]


def _problem(name: str, first: str, rows: list[tuple], answer) -> Problem:
    """rows は (式, 説明, 操作) の並び。"""
    steps = (Step(first), *(Step("", text, note, tuple(ops)) for text, note, ops in rows))
    return Problem(PREFIX + name, steps, (Fraction(answer),))


def _mark(n) -> str:
    return "-" if n < 0 else "+"


def _signed(n, size=_frac) -> str:
    return f"({_mark(n)}{size(n)})"


def _plain(n, size=_frac) -> str:
    return ("-" if n < 0 else "") + size(n)


def _inner(n: int) -> str:
    """式の途中に置く整数。負の数だけかっこに入れる。"""
    return f"({n})" if n < 0 else str(n)


def _sum_rows(a, b, size) -> tuple[str, str, tuple]:
    """a+b の符号を決めて、絶対値の計算にする行。"""
    if a * b > 0:
        return f"{_mark(a)}({size(a)}+{size(b)})", "共通の符号をつける", ("decide_sign",)
    big, small = (a, b) if abs(a) > abs(b) else (b, a)
    return f"{_mark(big)}({size(big)}-{size(small)})", "絶対値の大きいほうの符号", ("decide_sign",)


def _two_terms(rng: Random, a, b, size):
    """(a)+(b) か (a)-(b) の問題の式と、たし算に直すまでの行。たす数も返す。"""
    if rng.random() < 0.5:
        return f"{_signed(a, size)}+{_signed(b, size)}", [], b
    row = (f"{_signed(a, size)}+{_signed(-b, size)}", "ひき算をたし算に直す", ("to_addition",))
    return f"{_signed(a, size)}-{_signed(b, size)}", [row], -b


def add_subtract(rng: Random) -> Problem | None:
    a, b = rng.choice(DIGITS), rng.choice(DIGITS)
    first, rows, b = _two_terms(rng, a, b, _frac)
    if a + b == 0:
        return None
    rows += [_sum_rows(a, b, _frac), (str(a + b), "", ("calculate",))]
    return _problem("add_subtract", first, rows, a + b)


def decimal(rng: Random) -> Problem | None:
    a, b = (rng.choice((1, -1)) * rng.randint(1, 49) for _ in range(2))
    if a % 10 == 0 or b % 10 == 0:
        return None
    first, rows, b = _two_terms(rng, a, b, _tenths)
    if a + b == 0:
        return None
    rows += [_sum_rows(a, b, _tenths), (_plain(a + b, _tenths), "", ("calculate", "decimal_calculation"))]
    return _problem("decimal", first, rows, Fraction(a + b, 10))


def terms(rng: Random) -> Problem | None:
    values = [rng.choice(DIGITS) for _ in range(rng.choice((3, 4)))]
    wrapped = set(rng.sample(range(1, len(values)), rng.choice((1, 2))))
    if min(values) > 0 or max(values) < 0 or sum(values) == 0:
        return None
    first = str(values[0])
    for i, v in enumerate(values[1:], 1):
        if i not in wrapped:
            first += f"{v:+d}"
        elif rng.random() < 0.5:
            first += f"+({v:+d})"
        else:
            first += f"-({-v:+d})"

    def line(numbers):
        return "".join(f"{v:+d}" for v in numbers).removeprefix("+")

    rows = [(line(values), "かっこをはずす", ("open_sign",) * len(wrapped))]
    plus, minus = [v for v in values if v > 0], [v for v in values if v < 0]
    if plus + minus != values:
        rows.append((line(plus + minus), "正の項と負の項を集める", ("gather",)))
    rows.append((line((sum(plus), sum(minus))), "", ("calculate",) * ((len(plus) > 1) + (len(minus) > 1))))
    rows.append((str(sum(values)), "", ("calculate",)))
    return _problem("terms", first, rows, sum(values))


def fraction_add(rng: Random) -> Problem | None:
    m, n = rng.randint(2, 9), rng.randint(2, 9)
    p, q = rng.randint(1, m - 1), rng.randint(1, n - 1)
    size = lcm(m, n)
    if m == n or size > 24 or gcd(p, m) > 1 or gcd(q, n) > 1:
        return None
    a, b = rng.choice((1, -1)) * Fraction(p, m), rng.choice((1, -1)) * Fraction(q, n)
    first, rows, b = _two_terms(rng, a, b, _frac)

    def same(v):  # 分母をそろえた形。約分しない
        return rf"\frac{{{abs(int(v * size))}}}{{{size}}}"

    total = a + b
    rows += [(f"{_signed(a, same)}+{_signed(b, same)}", "通分する", ("common_denominator",)),
             _sum_rows(a, b, same), (_plain(total, same), "", ("calculate",))]
    if total.denominator != size:
        rows.append((_plain(total), "約分する", ("reduce",)))
    return _problem("fraction_add", first, rows, total)


def _product_sign(values) -> tuple[str, str]:
    """積の符号と、その理由。"""
    count = sum(v < 0 for v in values)
    mark = "-" if count % 2 else "+"
    if len(values) == 2:
        return mark, f"{'異なる' if count % 2 else '同じ'}符号なので${mark}$"
    return mark, f"負の数が{count}個なので${mark}$" if count else "すべて正の数なので$+$"


def multiply_divide(rng: Random) -> Problem | None:
    a, b = rng.choice(_BIG), rng.choice(_BIG)
    op, answer = TIMES, a * b
    if rng.random() < 0.5:
        op, a, answer = DIV, a * b, a
    mark, note = _product_sign((a, b))
    rows = [(f"{mark}({abs(a)}{op}{abs(b)})", note, ("decide_sign",)), (str(answer), "", ("calculate",))]
    return _problem("multiply_divide", f"{_signed(a)}{op}{_signed(b)}", rows, answer)


def power(rng: Random) -> Problem | None:
    n = rng.choice((2, 2, 3))
    a = rng.randint(2, 9 if n == 2 else 4)
    inside = rng.random() < 0.5  # (-a)^n か -a^n か
    value = (-a) ** n if inside else -a**n
    first = f"(-{a})^{n}" if inside else f"-{a}^{n}"
    written = TIMES.join([f"(-{a})"] * n) if inside else f"-({TIMES.join([str(a)] * n)})"
    if rng.random() < 0.2:
        rows = [(written, "かけ算に直す", ("expand_power",)), (str(value), "", ("calculate",))]
        return _problem("power", first, rows, value)
    b = rng.choice(_BIG)
    op = rng.choice((TIMES, DIV))
    if op == DIV and value % b:
        return None
    answer = value * b if op == TIMES else value // b
    if abs(answer) > 100:
        return None
    mark, note = _product_sign((value, b))
    rows = [(f"{written}{op}{_signed(b)}", "かけ算に直す", ("expand_power",)),
            (f"{_signed(value)}{op}{_signed(b)}", "", ("calculate",)),
            (f"{mark}({abs(value)}{op}{abs(b)})", note, ("decide_sign",)),
            (str(answer), "", ("calculate",))]
    return _problem("power", f"{first}{op}{_signed(b)}", rows, answer)


def _products(values, ops) -> tuple[str, list[tuple], Fraction]:
    """かけ算とわり算だけの式を、逆数のかけ算、符号、1つの分数の順に直す。"""
    first = _signed(values[0]) + "".join(op + _signed(v) for op, v in zip(ops, values[1:]))
    factors = [Fraction(values[0])] + [1 / Fraction(v) if op == DIV else Fraction(v) for op, v in zip(ops, values[1:])]
    answer = prod(factors)
    mark, note = _product_sign(factors)
    rows = []
    if DIV in ops:
        rows.append((TIMES.join(map(_signed, factors)), "逆数をかける", ("reciprocal",) * ops.count(DIV)))
    rows.append((f"{mark}({TIMES.join(map(_frac, factors))})", note, ("decide_sign",)))
    tops = [abs(f.numerator) for f in factors if abs(f.numerator) != 1] or [1]
    bottoms = [f.denominator for f in factors if f.denominator != 1]
    if bottoms:
        sign = mark.replace("+", "")
        rows.append((rf"{sign}\frac{{{TIMES.join(map(str, tops))}}}{{{TIMES.join(map(str, bottoms))}}}", "", ("calculate",)))
        common = gcd(prod(tops), prod(bottoms)) > 1
        if common or len(tops) > 1 or len(bottoms) > 1:
            rows.append((_plain(answer), "約分する" if common else "", ("reduce",) if common else ("calculate",)))
    else:
        rows.append((_plain(answer), "", ("calculate",) * (len(tops) - 1)))
    return first, rows, answer


def products(rng: Random) -> Problem | None:
    values = [rng.choice((1, -1)) * rng.randint(2, 12) for _ in range(3)]
    ops = [rng.choice((TIMES, DIV)) for _ in range(2)]
    first, rows, answer = _products(values, ops)
    if abs(answer) > 100 or answer.denominator > 9:
        return None
    return _problem("products", first, rows, answer)


def fraction_multiply(rng: Random) -> Problem | None:
    values = [rng.choice((1, -1)) * Fraction(rng.randint(1, 9), rng.randint(2, 9)) for _ in range(2)]
    if any(v.denominator == 1 for v in values):
        return None
    first, rows, answer = _products(values, [rng.choice((TIMES, DIV))])
    if abs(answer.numerator) > 20 or answer.denominator > 20 or "reduce" not in rows[-1][2]:
        return None  # 途中で約分できる問題だけにする
    return _problem("fraction_multiply", first, rows, answer)


def _term(rng: Random, kind: str):
    """四則の式の1つの項。(はじめの式, かっこと累乗を計算した式, 値) を返す。"""
    a, b = rng.choice(_BIG), rng.choice(_BIG)
    if kind == "number":
        return str(abs(a)), str(abs(a)), abs(a)
    if kind == "multiply":
        text = f"{_inner(a)}{TIMES}{_inner(b)}"
        return text, text, a * b
    if kind == "divide":
        text = f"{_inner(a * b)}{DIV}{_inner(b)}"
        return text, text, a
    if kind == "paren":
        c, d = rng.randint(1, 9), rng.randint(1, 9)
        if abs(c - d) < 2:
            return None
        return f"{_inner(a)}{TIMES}({c}-{d})", f"{_inner(a)}{TIMES}{_inner(c - d)}", a * (c - d)
    n = rng.randint(2, 5)
    return f"(-{n})^2{TIMES}{_inner(b)}", f"{n * n}{TIMES}{_inner(b)}", n * n * b


def mixed(rng: Random) -> Problem | None:
    simple = ("multiply", "divide")
    kinds = [rng.choice(("number",) + simple), rng.choice(simple + ("paren", "power"))]
    rng.shuffle(kinds)
    left, right = (_term(rng, kind) for kind in kinds)
    if left is None or right is None:
        return None
    op = rng.choice("+-")
    lines = [f"{x}{op}{y}" for x, y in zip(left[:2], right[:2])]
    a, b = left[2], right[2]
    answer = a + b if op == "+" else a - b
    if "(-" not in lines[0] or max(abs(a), abs(b), abs(answer)) > 50 or answer == 0:
        return None
    rows = []
    if lines[1] != lines[0]:
        rows.append((lines[1], "累乗を計算する", ("expand_power", "calculate")) if "power" in kinds else
                    (lines[1], "かっこの中が先", ("calculate",)))
    times, divide = TIMES in lines[1], DIV in lines[1]
    what = "・".join(["かけ算"] * times + ["わり算"] * divide)
    rows.append((f"{a}{op}{_inner(b)}", f"{what}を先にする", ("calculate",) * (2 - kinds.count("number"))))
    if b < 0:
        rows.append((f"{a}{'-' if op == '+' else '+'}{-b}", "かっこをはずす", ("open_sign",)))
    rows.append((str(answer), "", ("calculate",)))
    return _problem("mixed", lines[0], rows, answer)
