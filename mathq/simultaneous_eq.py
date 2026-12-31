"""中2・連立方程式。仕様は doc/10_型の仕様_中2連立方程式.md。"""
from dataclasses import dataclass
from fractions import Fraction
from math import gcd, lcm
from random import Random

from .expr import join_terms
from .linear_eq import _tenths
from .model import Problem, Step

PREFIX = "calc.j2.simultaneous_eq."
_MARKS = "①②③④⑤"
_ANSWERS = [n for n in range(-6, 7) if n]
_COEFS = [n for n in range(-7, 8) if n]


@dataclass(frozen=True)
class _Eq:
    """ax+by=c と、その番号。"""
    a: int
    b: int
    c: int
    mark: str = ""

    @property
    def left(self) -> str:
        return join_terms((self.a, "x"), (self.b, "y"))


def _wrap(n: int) -> str:
    return f"({n})" if n < 0 else str(n)


def _plan(eqs) -> tuple[int, int, int]:
    """消す文字（0 は x、1 は y）と、それぞれの式にかける数。手順が最も短いものを選ぶ。"""
    options = []
    for var in (0, 1):
        p, q = ((e.a, e.b)[var] for e in eqs)
        size = lcm(p, q)
        m, n = size // abs(p), size // abs(q)
        options.append(((m > 1) + (n > 1), size, p * q > 0, var, m, n))  # 同じ手間なら、たすほうを選ぶ
    return min(options)[3:]


def _cost(eqs) -> int:
    return sum(m > 1 for m in _plan(eqs)[1:])


def _isolate(var: str, coef: int, value: int) -> list[Step]:
    """coef*var=coef*value の次の行。"""
    return [Step(var, str(value), f"両辺を${coef}$でわる", ("divide",))] if coef != 1 else []


def _put_back(eq: _Eq, known: str, value: int, other: int) -> list[Step]:
    """求めた値を eq に代入して、もう一方の文字を求める。"""
    known_first = known == "x"
    k, m = (eq.a, eq.b) if known_first else (eq.b, eq.a)
    unknown = "y" if known_first else "x"
    size = f"{abs(k)}\\times{_wrap(value)}" if abs(k) > 1 else (str(value) if known_first and k > 0 else _wrap(value))
    term = ("-" if k < 0 else "" if known_first else "+") + size
    rest = join_terms((m, unknown))
    joined = term + ("+" if m > 0 else "") + rest if known_first else rest + term
    plain = join_terms((k * value, ""), (m, unknown)) if known_first else join_terms((m, unknown), (k * value, ""))
    steps = [Step(joined, str(eq.c), f"${known}={value}$を{eq.mark}に代入", ("substitute_value",))]
    if plain != joined:
        steps.append(Step(plain, str(eq.c)))
    steps.append(Step(rest, join_terms((eq.c, ""), (-k * value, "")), f"${k * value}$を移項する", ("transpose",)))
    steps.append(Step(rest, str(m * other), "", ("combine",)))
    return steps + _isolate(unknown, m, other)


def _answer(x: int, y: int) -> Step:
    return Step(system=(("x", str(x)), ("y", str(y))))


def _eliminate(eqs, x: int, y: int, used: int) -> list[Step]:
    """加減法で解く。used は、すでに使った番号の数。"""
    var, m, n = _plan(eqs)
    steps, ready = [], []
    for eq, times in zip(eqs, (m, n)):
        if times > 1:
            new = _Eq(eq.a * times, eq.b * times, eq.c * times, _MARKS[used])
            used += 1
            steps.append(Step(new.left, str(new.c), rf"{eq.mark}$\times{times}$ …{new.mark}", ("multiply_equation",)))
            eq = new
        ready.append(eq)
    p, q = ready
    add = (p.a, p.b)[var] * (q.a, q.b)[var] < 0
    sign = 1 if add else -1
    remain = lambda e: (e.b, e.a)[var]
    if not add and remain(p) - remain(q) < 0:  # 残る文字の係数が正になる順にひく
        p, q = q, p
    coef = remain(p) + sign * remain(q)
    kept, value, other = ("y", y, x) if var == 0 else ("x", x, y)
    op = "+" if add else "-"
    steps.append(Step(f"({p.left}){op}({q.left})", f"{p.c}{op}{_wrap(q.c)}", f"{p.mark}${op}${q.mark}", ("eliminate",)))
    steps.append(Step(join_terms((coef, kept)), str(coef * value), "", ("combine",)))
    steps += _isolate(kept, coef, value)
    easy = min(eqs, key=lambda e: (abs((e.b, e.a)[kept == "y"]), abs(e.c)))
    return steps + _put_back(easy, kept, value, other) + [_answer(x, y)]


def _equation(rng: Random, x: int, y: int) -> _Eq | None:
    a, b = rng.randint(1, 7), rng.choice(_COEFS)
    c = a * x + b * y
    return _Eq(a, b, c) if 1 <= abs(c) <= 40 and gcd(a, b, c) == 1 else None


def _numbered(*eqs, marks=_MARKS):
    return [_Eq(e.a, e.b, e.c, mark) for e, mark in zip(eqs, marks)]


def _independent(p: _Eq, q: _Eq) -> bool:
    return p.a * q.b != p.b * q.a


def _problem(name, first, steps, x, y) -> Problem:
    return Problem(PREFIX + name, (first, *steps), (Fraction(x), Fraction(y)))


def _system(*sides) -> Step:
    return Step(system=tuple(sides), marks=_MARKS[:len(sides)])


def _pick(rng: Random, costs):
    """係数が整数の2つの式。costs は、何倍かする式の数の候補。"""
    x, y = rng.choice(_ANSWERS), rng.choice(_ANSWERS)
    p, q = _equation(rng, x, y), _equation(rng, x, y)
    if not p or not q or not _independent(p, q):
        return None
    eqs = _numbered(p, q)
    var, m, n = _plan(eqs)
    if (m > 1) + (n > 1) not in costs or max(m, n) * max(abs(v) for e in eqs for v in (e.a, e.b)) > 40:
        return None
    return eqs, x, y


def _standard(name: str, cost: int):
    def generate(rng: Random) -> Problem | None:
        picked = _pick(rng, (cost,))
        if picked is None:
            return None
        eqs, x, y = picked
        return _problem(name, _system(*((e.left, str(e.c)) for e in eqs)), _eliminate(eqs, x, y, 2), x, y)
    return generate


add_subtract = _standard("add_subtract", 0)
multiply_one = _standard("multiply_one", 1)
multiply_both = _standard("multiply_both", 2)


def substitute(rng: Random) -> Problem | None:
    """y=mx+k と ax+by=c。x と y を入れかえた形も出す。"""
    values = dict(x=rng.choice(_ANSWERS), y=rng.choice(_ANSWERS))
    known, solved = ("x", "y") if rng.random() < 0.6 else ("y", "x")
    m = rng.choice([n for n in range(-4, 5) if n])
    k = values[solved] - m * values[known]
    a, b = rng.choice(_COEFS), rng.choice(_COEFS)  # a は known、b は solved の係数
    c = a * values[known] + b * values[solved]
    coef = a + b * m
    if not 1 <= abs(k) <= 9 or not 1 <= abs(c) <= 40 or not coef or gcd(a, b, c) > 1 or (a if known == "x" else b) < 0:
        return None
    inner = join_terms((m, known), (k, ""))
    head = "" if abs(b) == 1 else str(abs(b))
    first, second = join_terms((a, known)), f"{head}({inner})"
    if known == "x":
        left = join_terms((a, "x"), (b, "y"))
        put = first + ("-" if b < 0 else "+") + second
        opened = join_terms((a, known), (b * m, known), (b * k, ""))
        moved = join_terms((a, known), (b * m, known))
    else:
        left = join_terms((b, "x"), (a, "y"))
        put = second + ("+" if a > 0 else "") + first
        opened = join_terms((b * m, known), (b * k, ""), (a, known))
        moved = join_terms((b * m, known), (a, known))
    value = values[known]
    steps = [
        Step(put, str(c), "①を②に代入", ("substitute_expression",)),
        Step(opened, str(c), "かっこをはずす", ("expand",)),
        Step(moved, join_terms((c, ""), (-b * k, "")), f"${b * k}$を移項する", ("transpose",)),
        Step(join_terms((coef, known)), str(coef * value), "", ("combine", "combine")),
        *_isolate(known, coef, value),
        Step(solved, ("-" if m < 0 else "") + (f"{abs(m)}\\times{_wrap(value)}" if abs(m) > 1 else _wrap(value) if m < 0 else str(value))
             + f"{k:+d}", f"${known}={value}$を①に代入", ("substitute_value",)),
        Step(solved, str(values[solved]), "", ("combine",)),
        _answer(values["x"], values["y"]),
    ]
    return _problem("substitute", _system((solved, inner), (left, str(c))), steps, values["x"], values["y"])


def _after_tidy(name, first_left, first_right, tidy, picked) -> Problem:
    """①を整理して③とし、③と②で解く。"""
    (p, q), x, y = picked
    third = _Eq(p.a, p.b, p.c, "③")
    return _problem(name, _system((first_left, first_right), (q.left, str(q.c))),
                    tidy(third) + _eliminate([third, q], x, y, 3), x, y)


def paren(rng: Random) -> Problem | None:
    picked = _pick(rng, (0, 1))
    if picked is None:
        return None
    p = picked[0][0]
    inner = rng.choice([n for n in range(-4, 5) if n])
    outer = p.b - p.a * inner  # a(x+inner*y)+outer*y
    if p.a == 1 or not 1 <= abs(outer) <= 9:
        return None
    left = f"{p.a}({join_terms((1, 'x'), (inner, 'y'))})" + ("+" if outer > 0 else "") + join_terms((outer, "y"))
    opened = join_terms((p.a, "x"), (p.a * inner, "y"), (outer, "y"))
    return _after_tidy("paren", left, str(p.c), lambda e: [
        Step(opened, str(p.c), "①のかっこをはずす", ("expand",)),
        Step(e.left, str(e.c), "…③", ("combine",)),
    ], picked)


def decimal(rng: Random) -> Problem | None:
    picked = _pick(rng, (0, 1))
    if picked is None:
        return None
    p = picked[0][0]
    left = join_terms((p.a, "x"), (p.b, "y"), fmt=_tenths)
    return _after_tidy("decimal", left, join_terms((p.c, ""), fmt=_tenths), lambda e: [
        Step(e.left, str(e.c), r"①$\times10$ …③", ("scale_decimal",)),
    ], picked)


def fraction(rng: Random) -> Problem | None:
    x, y = rng.choice(_ANSWERS), rng.choice(_ANSWERS)
    m, n, sign = rng.randint(2, 6), rng.randint(2, 6), rng.choice((1, -1))
    size = lcm(m, n)
    value = Fraction(x, m) + sign * Fraction(y, n)
    q = _equation(rng, x, y)
    if m == n or value.denominator > 1 or value == 0 or not q:
        return None
    p = _Eq(size // m, sign * size // n, int(value * size))
    if not _independent(p, q) or _cost([p, q]) > 1:
        return None
    left = rf"\frac{{x}}{{{m}}}{'+' if sign > 0 else '-'}\frac{{y}}{{{n}}}"
    return _after_tidy("fraction", left, str(value), lambda e: [
        Step(e.left, str(e.c), rf"①$\times{size}$ …③", ("clear_fraction",)),
    ], (_numbered(p, q), x, y))


def chain(rng: Random) -> Problem | None:
    """A=B=C の形。C は数とする。"""
    x, y = rng.choice(_ANSWERS), rng.choice(_ANSWERS)
    p, a = _equation(rng, x, y), rng.randint(1, 7)
    if not p or (p.c - a * x) % y:
        return None
    q = _Eq(a, (p.c - a * x) // y, p.c)  # p と右辺が同じ式
    if not 1 <= abs(q.b) <= 7 or gcd(q.a, q.b, q.c) > 1 or not _independent(p, q) or _cost([p, q]) > 1:
        return None
    eqs = _numbered(p, q)
    pair = Step(system=tuple((e.left, str(e.c)) for e in eqs), marks="①②", ops=("split_chain",))
    return _problem("chain", Step(p.left, f"{q.left}={p.c}"), [pair] + _eliminate(eqs, x, y, 2), x, y)
