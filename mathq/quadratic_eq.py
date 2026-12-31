"""中3・二次方程式。係数の範囲と途中式は doc/08_型の仕様_中3二次方程式.md。"""
from fractions import Fraction
from math import gcd
from random import Random

from .expr import DIGITS, OR, Surd, join_terms, root, split_square
from .model import Problem, Step

PREFIX = "calc.j3.quadratic_eq."
_MAX_ROOT = 15  # 簡単にした後の、根号の中の上限


def _poly(a: int, b: int, c: int) -> str:
    return join_terms((a, "x^2"), (b, "x"), (c, ""))


def _x(p: int) -> str:
    """x+p"""
    return join_terms((1, "x"), (p, ""))


def _problem(name: str, steps: list[Step], *answers) -> Problem:
    return Problem(PREFIX + name, tuple(steps), tuple(answers))


def _take_root(p: int, n: int) -> tuple[list[Step], tuple]:
    """(x+p)^2=n の次の行から答えまで。p は0でもよい。"""
    s, d = split_square(n)
    steps = []
    if s > 1 and d > 1:
        steps.append(Step(_x(p), rf"\pm\sqrt{{{n}}}", "平方根を求める", ("take_root",)))
        steps.append(Step(_x(p), rf"\pm{root(n)}", "根号の中を簡単にする", ("simplify_root",)))
    else:
        steps.append(Step(_x(p), rf"\pm{root(n)}", "平方根を求める", ("take_root",)))
    if p:
        steps.append(Step("x", rf"{-p}\pm{root(n)}", f"${p}$を移項する", ("transpose",)))
        if d == 1:
            steps.append(Step("x", f"{-p - s},{-p + s}", "", ("combine", "combine")))
    return steps, (Surd.make(-p, -s, d), Surd.make(-p, s, d))


def _factor(r: int, s: int) -> tuple[list[Step], tuple]:
    """x^2-(r+s)x+rs=0 の次の行から答えまで。"""
    r, s = sorted((r, s))
    if r == s:
        return [Step(f"({_x(-r)})^2", "0", "因数分解する", ("factor",)),
                Step(_x(-r), "0", "", ("zero_product",)),
                Step("x", str(r), "", ("transpose",))], (Fraction(r),)
    if r * s == 0:
        other = r + s
        return [Step(f"x({_x(-other)})", "0", "$x$でくくる", ("common_factor",)),
                Step("x", f"0{OR}{_x(-other)}=0", "", ("zero_product",)),
                Step("x", f"0,{other}", "", ("transpose",))], (Fraction(0), Fraction(other))
    return [Step(f"({_x(-r)})({_x(-s)})", "0", "因数分解する", ("factor",)),
            Step(_x(-r), f"0{OR}{_x(-s)}=0", "", ("zero_product",)),
            Step("x", f"{r},{s}", "", ("transpose", "transpose"))], (Fraction(r), Fraction(s))


def square_root(rng: Random) -> Problem | None:
    a, n = rng.randint(1, 5), rng.randint(2, 50)
    if a * n > 99 or split_square(n)[1] > _MAX_ROOT:
        return None
    steps = [Step(_poly(a, 0, 0), str(a * n))]
    if rng.random() < 0.5:
        steps = [Step(_poly(a, 0, -a * n), "0"),
                 Step(_poly(a, 0, 0), str(a * n), f"${-a * n}$を移項する", ("transpose",))]
    if a > 1:
        steps.append(Step("x^2", str(n), f"両辺を${a}$でわる", ("divide",)))
    rest, answers = _take_root(0, n)
    return _problem("square_root", steps + rest, *answers)


def shifted_square(rng: Random) -> Problem | None:
    p, n = rng.choice(DIGITS), rng.randint(2, 50)
    if split_square(n)[1] > _MAX_ROOT:
        return None
    rest, answers = _take_root(p, n)
    return _problem("shifted_square", [Step(f"({_x(p)})^2", str(n))] + rest, *answers)


def factor(rng: Random) -> Problem | None:
    r, s = rng.randint(-9, 9), rng.randint(-9, 9)
    if r + s == 0 or abs(r + s) > 12 or abs(r * s) > 40:
        return None
    rest, answers = _factor(r, s)
    return _problem("factor", [Step(_poly(1, -r - s, r * s), "0")] + rest, *answers)


def completing_square(rng: Random) -> Problem | None:
    p, c = rng.choice(DIGITS), rng.randint(-20, 20)
    n = p * p - c
    if abs(p) > 6 or c == 0 or not 2 <= n <= 50 or not 2 <= split_square(n)[1] <= _MAX_ROOT:
        return None
    square = f"{abs(p)}^2"
    left = join_terms((1, "x^2"), (2 * p, "x"))
    rest, answers = _take_root(p, n)
    return _problem("completing_square", [
        Step(_poly(1, 2 * p, c), "0"),
        Step(left, str(-c), f"${c}$を移項する", ("transpose",)),
        Step(f"{left}+{square}", f"{-c}+{square}", f"両辺に${square}$をたす", ("complete_square",)),
        Step(f"({_x(p)})^2", str(n), "左辺を平方の形にする", ("combine",)),
    ] + rest, *answers)


def _over(p: int, s: int, d: int, q: int) -> str:
    """(p±s√d)/q"""
    top = rf"{p}\pm{root(s * s * d)}"
    return top if q == 1 else rf"\frac{{{top}}}{{{q}}}"


def formula(rng: Random) -> Problem | None:
    a, b, c = rng.randint(1, 5), rng.choice(DIGITS), rng.choice(DIGITS)
    inside = b * b - 4 * a * c
    if not 2 <= inside <= 99 or gcd(a, b, c) > 1 or (a == 1 and b % 2 == 0):
        return None
    s, d = split_square(inside)
    if d == 1:  # 因数分解で解けるので、解の公式は最短ではない
        return None

    def wrap(n):
        return f"({n})" if n < 0 else str(n)

    q = 2 * a
    steps = [
        Step(_poly(a, b, c), "0"),
        Step("x", rf"\frac{{-{wrap(b)}\pm\sqrt{{{wrap(b)}^2-4\times{a}\times{wrap(c)}}}}}{{2\times{a}}}",
             "解の公式に代入する", ("substitute",), note_above=True),
        Step("x", rf"\frac{{{-b}\pm\sqrt{{{inside}}}}}{{{q}}}", "", ("compute_root",)),
    ]
    if s > 1:
        steps.append(Step("x", _over(-b, s, d, q), "根号の中を簡単にする", ("simplify_root",)))
    g = gcd(b, s, q)
    if g > 1:
        steps.append(Step("x", _over(-b // g, s // g, d, q // g), "約分する", ("reduce",)))
    return _problem("formula", steps, Surd.make(Fraction(-b, q), Fraction(-s, q), d),
                    Surd.make(Fraction(-b, q), Fraction(s, q), d))


def rearrange(rng: Random) -> Problem | None:
    a, b, c = (rng.choice(DIGITS) for _ in range(3))
    r = rng.randint(-9, 9)
    s = c - a - b - r  # 整理すると x^2+(a+b-c)x+(ab-d)=0
    d = a * b - r * s
    if abs(s) > 9 or r + s == 0 or abs(r + s) > 12 or abs(r * s) > 40 or not 1 <= abs(d) <= 20:
        return None
    a, b = sorted((a, b))
    first = f"({_x(a)})^2" if a == b else f"({_x(a)})({_x(b)})"
    right = join_terms((c, "x"), (d, ""))
    rest, answers = _factor(r, s)
    return _problem("rearrange", [
        Step(first, right),
        Step(_poly(1, a + b, a * b), right, "展開する", ("expand_product",)),
        Step(join_terms((1, "x^2"), (a + b, "x"), (a * b, ""), (-c, "x"), (-d, "")), "0",
             "右辺を$0$にする", ("transpose", "transpose")),
        Step(_poly(1, -r - s, r * s), "0", "", ("combine",) * (1 + (a + b != 0))),
    ] + rest, *answers)
