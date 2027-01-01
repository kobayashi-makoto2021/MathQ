"""グラフを使わない関数の問題（中1〜中3）。仕様は doc/13_型の仕様_関数.md。

条件は head の文章で示す。env は途中式の a、b の値、formula は y を x で表した式。
"""
from fractions import Fraction
from random import Random

from .expr import DIGITS, join_terms, plain, wrap
from .graph import INVERSE, LINEAR, PROPORTIONAL, QUADRATIC, _formula, inverse_formula
from .linear_eq import _solve
from .model import Problem, Step

TIMES = r"\times "
_SMALL = [n for n in range(-6, 7) if n]


def _words(type_id, head, steps, formula, env=()) -> Problem:
    return Problem(type_id, tuple(steps), (), head=head, formula=formula,
                   env=tuple((name, Fraction(value)) for name, value in env))


def _find_a(size: int, y: int, a: Fraction) -> list[Step]:
    """size*a=y から a を求める行。"""
    steps = [Step(join_terms((size, "a")), str(y), "", ("calculate",))]
    if size != 1:
        steps.append(Step("a", plain(a), f"両辺を${size}$でわる", ("divide",)))
    return steps


def proportional_formula(rng: Random) -> Problem | None:
    x, a = rng.choice([n for n in DIGITS if n != 1]), Fraction(rng.choice(DIGITS), rng.choice((1, 1, 2, 3, 4, 5)))
    y = a * x
    if y.denominator > 1 or abs(y) > 50:
        return None
    formula = _formula(a, "x")
    return _words(PROPORTIONAL + "formula", f"$y$は$x$に比例し、$x={x}$のとき$y={y}$", [
        Step(text="比例なので、$y=ax$とおく。"),
        Step(str(y), rf"a{TIMES}{wrap(x)}", f"$x={x}$、$y={y}$を代入", ("substitute_point",)),
        *_find_a(x, y, a), Step("y", formula)], formula, [("a", a)])


def inverse_from_point(rng: Random) -> Problem | None:
    x, y = rng.choice([n for n in DIGITS if n != 1]), rng.choice(DIGITS)
    a = x * y
    return _words(INVERSE + "formula", f"$y$は$x$に反比例し、$x={x}$のとき$y={y}$", [
        Step(text=r"反比例なので、$y=\dfrac{a}{x}$とおく。"),
        Step(str(y), rf"\frac{{a}}{{{x}}}", f"$x={x}$、$y={y}$を代入", ("substitute_point",)),
        Step(rf"{y}{TIMES}{wrap(x)}", "a", f"両辺に${x}$をかける", ("calculate",)),
        Step("a", str(a)), Step("y", inverse_formula(a))], inverse_formula(a), [("a", a)])


def _put(a: Fraction, value: str) -> str:
    """ax の x に数を入れた式。"""
    if abs(a) == 1:
        return ("-" if a < 0 else "") + (value if a < 0 or value[0] != "(" else value[1:-1])
    return f"{plain(a)}{TIMES}{value}"


def _line_value(a: Fraction, x: int, tail: str) -> list[str]:
    """ax+tail の x に数を入れた式と、計算した式。"""
    return [f"{_put(a, wrap(x))}{tail}", f"{plain(a * x)}{tail}"]


def _find_b(a: Fraction, x: int, y: int) -> list[Step]:
    b = y - a * x
    rows = _line_value(a, x, "+b")
    steps = [Step(text=f"$y={_formula(a, 'x')}+b$とおく。"),
             Step(str(y), rows[0], f"$x={x}$、$y={y}$を代入", ("substitute_point",)),
             *([Step(str(y), rows[1], "", ("calculate",))] if rows[1] != rows[0] else []),
             Step("b", f"{y}{int(-a * x):+d}", "", ("transpose",)), Step("b", str(b), "", ("calculate",))]
    return steps + [Step("y", _formula(a, "x", int(b)))]


def linear_point(rng: Random) -> Problem | None:
    """傾きか切片と、通る1点から式を求める。"""
    a = Fraction(rng.choice(_SMALL), rng.choice((1, 1, 1, 2, 3)))
    x, y = rng.choice(_SMALL), rng.choice(DIGITS)
    b = y - a * x
    if b.denominator > 1 or b == 0 or abs(b) > 12 :
        return None
    formula = _formula(a, "x", int(b))
    env = [("a", a), ("b", b)]
    if rng.random() < 0.6:
        return _words(LINEAR + "point", f"傾きが${plain(a)}$で、点$({x},{y})$を通る直線", _find_b(a, x, y), formula, env)
    if x == 1:
        return None
    steps = [Step(text=f"$y=ax{int(b):+d}$とおく。"),
             Step(str(y), f"a{TIMES}{wrap(x)}{int(b):+d}", f"$x={x}$、$y={y}$を代入", ("substitute_point",)),
             Step(join_terms((x, "a")), f"{y}{int(-b):+d}", "左辺と右辺を入れかえ、移項する", ("transpose",))]
    steps += _find_a(x, y - int(b), a)
    return _words(LINEAR + "point", f"切片が${b}$で、点$({x},{y})$を通る直線", steps + [Step("y", formula)], formula, env)


def linear_two_points(rng: Random) -> Problem | None:
    a = Fraction(rng.choice(_SMALL), rng.choice((1, 1, 1, 2, 3)))
    x1, x2 = sorted(rng.sample(_SMALL, 2))
    y1 = rng.choice(DIGITS)
    b = y1 - a * x1
    y2 = a * x2 + b
    if b.denominator > 1 or y2.denominator > 1 or b == 0 or abs(b) > 12 or not 1 <= abs(y2) <= 12:
        return None
    y2 = int(y2)
    steps = [Step(text="傾き$a$は、2点の座標から求める。"),
             Step("a", rf"\frac{{{y2}-{wrap(y1)}}}{{{x2}-{wrap(x1)}}}", "", ("find_slope",)),
             Step("a", rf"\frac{{{y2 - y1}}}{{{x2 - x1}}}", "", ("calculate",) * 2)]
    if plain(a) != rf"\frac{{{y2 - y1}}}{{{x2 - x1}}}":
        steps.append(Step("a", plain(a), "約分する" if x2 - x1 > 1 else "", ("reduce",) * (x2 - x1 > 1)))
    near = min(((x1, y1), (x2, y2)), key=lambda p: (abs(p[0]), p[0] < 0))
    return _words(LINEAR + "two_points", f"2点$({x1},{y1})$、$({x2},{y2})$を通る直線", steps + _find_b(a, *near),
                  _formula(a, "x", int(b)), [("a", a), ("b", b)])


def linear_change(rng: Random) -> Problem | None:
    """変化の割合と、yの増加量。"""
    a = Fraction(rng.choice(DIGITS), rng.choice((1, 1, 2, 3, 4)))
    b, size, start = rng.choice(DIGITS), rng.randint(2, 9), rng.choice(_SMALL)
    grow = a * size
    if abs(a) == 1 or grow.denominator > 1:
        return None
    formula = _formula(a, "x", b)
    head = f"関数$y={formula}$で、" + (f"$x$の増加量が${size}$の" if rng.random() < 0.5 else
                                    f"$x$の値が${start}$から${start + size}$まで増加する")
    steps = [Step(text=f"一次関数の変化の割合は一定で、$x$の係数の${plain(a)}$", ops=("read_slope",))]
    if "から" in head:
        steps += [Step(text="$x$の増加量は"), Step(f"{start + size}-{wrap(start)}", str(size), "", ("calculate",))]
    steps += [Step(text="（$y$の増加量）＝（変化の割合）×（$x$の増加量）"),
              Step(f"{plain(a)}{TIMES}{size}", str(grow), "", ("calculate",))]
    return _words(LINEAR + "change", head + "ときの$y$の増加量", steps, formula)


def _value_text(x: int, a: Fraction, b: int, square: bool) -> Step:
    """x=… のときの y の値を求める行。"""
    value = a * x * x if square else a * x + b
    row = _put(a, wrap(x)) if not square else f"{wrap(x)}^2" if a == 1 else _put(a, f"{wrap(x)}^2")
    return Step(text=f"$x={x}$のとき、$y={row}{'' if square else f'{b:+d}'}={value}$", ops=("substitute_value", "calculate"))


def _range(type_id, formula, a, b, low, high, square: bool) -> Problem:
    """x の変域から y の変域を求める。"""
    head = rf"関数$y={formula}$で、$x$の変域が${low}\leqq x\leqq {high}$のときの$y$の変域"
    steps = [_value_text(x, a, b, square) for x in (low, high)]
    values = [a * x * x if square else a * x + b for x in (low, high)]
    if square and low <= 0 <= high:
        steps.append(Step(text=f"$x$の変域に$0$がふくまれるので、$x=0$のとき$y=0$が{'最小' if max(values) > 0 else '最大'}になる。",
                          ops=("check_zero",)))
        values.append(0)
    return _words(type_id, head, steps + [Step(rf"{min(values)}\leqq y\leqq {max(values)}")], formula)


def linear_range(rng: Random) -> Problem | None:
    a, b = Fraction(rng.choice(_SMALL), rng.choice((1, 1, 2, 3))), rng.choice(DIGITS)
    low, high = sorted(rng.sample(_SMALL, 2))
    if (a * low).denominator > 1 or (a * high).denominator > 1:
        return None
    return _range(LINEAR + "range", _formula(a, "x", b), a, b, low, high, False)


def quadratic_range(rng: Random) -> Problem | None:
    a = Fraction(rng.choice((-3, -2, -1, 1, 2, 3)), rng.choice((1, 1, 2, 3, 4)))
    low, high = sorted(rng.sample(_SMALL, 2))
    if (a * low * low).denominator > 1 or (a * high * high).denominator > 1 or low == -high or abs(a) * 36 > 110:
        return None
    return _range(QUADRATIC + "range", _formula(a, "x^2"), a, 0, low, high, True)


def intersection(rng: Random) -> Problem | None:
    """2直線の交点。連立方程式として解く。"""
    a, c = rng.choice(_SMALL), rng.choice(_SMALL)
    x, b = rng.choice(_SMALL), rng.choice(DIGITS)
    y = a * x + b
    d = y - c * x
    if a == c or d == 0 or abs(d) > 12 or abs(y) > 12 or d == b:
        return None
    f, g = join_terms((a, "x"), (b, "")), join_terms((c, "x"), (d, ""))
    first = Step(f, g, "①を②に代入", ("substitute_expression",))
    steps = [Step(system=(("y", f), ("y", g)), marks="①②")] + _solve(a, b, c, d, first)
    lead = {1: "", -1: "-"}.get(a, f"{a}{TIMES}")
    steps += [Step("y", f"{lead}{wrap(x) if lead else x}{b:+d}", f"$x={x}$を①に代入", ("substitute_value",)),
              Step("y", str(y), "", ("calculate",)), Step(system=(("x", str(x)), ("y", str(y))))]
    return Problem(LINEAR + "intersection", tuple(steps), (Fraction(x), Fraction(y)))


def quadratic_formula(rng: Random) -> Problem | None:
    x, a = rng.choice([n for n in _SMALL if n != 1]), Fraction(rng.choice((-4, -3, -2, -1, 1, 2, 3, 4)), rng.choice((1, 1, 2, 3, 4)))
    y = a * x * x
    if y.denominator > 1 or abs(y) > 100:
        return None
    formula = _formula(a, "x^2")
    return _words(QUADRATIC + "formula", f"$y$は$x$の2乗に比例し、$x={x}$のとき$y={y}$", [
        Step(text="2乗に比例するので、$y=ax^2$とおく。"),
        Step(str(y), rf"a{TIMES}{wrap(x)}^2", f"$x={x}$、$y={y}$を代入", ("substitute_point",)),
        *_find_a(x * x, y, a), Step("y", formula)], formula, [("a", a)])


def quadratic_rate(rng: Random) -> Problem | None:
    a = Fraction(rng.choice((-4, -3, -2, -1, 1, 2, 3, 4)), rng.choice((1, 1, 2, 3)))
    low, high = sorted(rng.sample(_SMALL, 2))
    p, q = a * low * low, a * high * high
    rate = a * (low + high)
    if p.denominator > 1 or q.denominator > 1 or low == -high or max(abs(p), abs(q)) > 100 or rate.denominator > 1:
        return None
    steps = [_value_text(x, a, 0, True) for x in (low, high)]
    steps += [Step(text="（変化の割合）＝（$y$の増加量）÷（$x$の増加量）"),
              Step(rf"\frac{{{q}-{wrap(p)}}}{{{high}-{wrap(low)}}}", "", "", ("find_slope",)),
              Step("", rf"\frac{{{q - p}}}{{{high - low}}}", "", ("calculate",) * 2)]
    if high - low > 1:
        steps.append(Step("", str(rate), "", ("calculate",)))
    else:
        steps[-1] = Step("", str(q - p), "", ("calculate",) * 2)
    return _words(QUADRATIC + "rate", f"関数$y={_formula(a, 'x^2')}$で、$x$の値が${low}$から${high}$まで増加するときの変化の割合",
                  steps, _formula(a, "x^2"))
