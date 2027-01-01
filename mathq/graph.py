"""中1・比例と反比例、中2・一次関数、中3・関数 y=ax^2 のグラフ。仕様は doc/09_型の仕様_グラフ.md。"""
from fractions import Fraction
from math import gcd
from random import Random

from .model import Graph, Problem, Step

PROPORTIONAL = "calc.j1.proportional."
INVERSE = "calc.j1.inverse."
LINEAR = "calc.j2.linear_func."
QUADRATIC = "calc.j3.quadratic_func."
_HALF = Fraction(1, 2)
# グラフをかくときは、方眼の交点を5つ以上通るものに限る
_DRAW = [Fraction(n) for n in (1, 2, 3)] + [_HALF, Fraction(1, 3), Fraction(1, 4), Fraction(3, 4)]
_READ = _DRAW + [Fraction(3, 2), Fraction(2, 3)]


def _coef(n: Fraction) -> str:
    size = abs(n)
    text = str(size) if size.denominator == 1 else rf"\frac{{{size.numerator}}}{{{size.denominator}}}"
    return ("-" if n < 0 else "") + text


def _formula(a: Fraction, var: str, b: int = 0) -> str:
    head = {1: "", -1: "-"}.get(a, _coef(a)) + var
    return head + (f"{b:+d}" if b else "")


def _fraction_op(a: Fraction) -> tuple[str, ...]:
    return ("fraction_coefficient",) if a.denominator > 1 else ()


def _line(rng: Random):
    """傾き、切片、切片の次に読む点。"""
    p, q = rng.choice([n for n in range(-4, 5) if n]), rng.randint(1, 4)
    b = rng.choice([n for n in range(-5, 6) if n])
    if gcd(p, q) > 1 or abs(b + p) > 5:
        return None
    return Fraction(p, q), b, (q, b + p)


def _move(slope: Fraction) -> str:
    p, q = slope.numerator, slope.denominator
    return f"右へ${q}$、{'上' if p > 0 else '下'}へ${abs(p)}$"


def _line_graph(slope, b, point, shown):
    return Graph((Fraction(0), slope, Fraction(b)), ((0, b), point), (-6, 6), (-6, 6), shown)


def draw_line(rng: Random) -> Problem | None:
    line = _line(rng)
    if line is None:
        return None
    slope, b, point = line
    return Problem(LINEAR + "draw", (
        Step("y", _formula(slope, "x", b), ops=_fraction_op(slope)),
        Step(text=f"切片が${b}$なので、点$(0,{b})$を通る。", ops=("plot_intercept",)),
        Step(text=f"傾きが${_coef(slope)}$なので、そこから{_move(slope)}進んだ"
                  f"点$({point[0]},{point[1]})$を通る。", ops=("plot_slope",)),
        Step(text="この2点を通る直線をひく。", ops=("draw_curve",)),
    ), (), _line_graph(slope, b, point, False))


def read_line(rng: Random) -> Problem | None:
    line = _line(rng)
    if line is None:
        return None
    slope, b, point = line
    return Problem(LINEAR + "read", (
        Step(text=f"点$(0,{b})$を通るので、切片は${b}$", ops=("read_intercept",)),
        Step(text=f"そこから{_move(slope)}進むと、点$({point[0]},{point[1]})$を通る。"),
        Step(text=f"よって、傾きは${_coef(slope)}$", ops=("read_slope",)),
        Step("y", _formula(slope, "x", b), ops=_fraction_op(slope)),
    ), (), _line_graph(slope, b, point, True))


def _lattice(a: Fraction) -> list[tuple[int, int]]:
    """図の中で、グラフが通る方眼の交点。"""
    return [(x, int(a * x * x)) for x in range(-6, 7)
            if (a * x * x).denominator == 1 and abs(a * x * x) <= 12]


def _parabola(a, points, shown):
    return Graph((a, Fraction(0), Fraction(0)), tuple(points), (-6, 6), (-1, 12) if a > 0 else (-12, 1), shown)


def draw_parabola(rng: Random) -> Problem:
    a = rng.choice(_DRAW) * rng.choice((1, -1))
    points = _lattice(a)
    return Problem(QUADRATIC + "draw", (
        Step("y", _formula(a, "x^2"), ops=_fraction_op(a)),
        Step(text="$y$が整数になる$x$を選んで、表を作る。", table=tuple(points), ops=("make_table",)),
        Step(text="点をとり、なめらかな曲線で結ぶ。", ops=("draw_curve",)),
    ), (), _parabola(a, points, False))


def read_parabola(rng: Random) -> Problem:
    a = rng.choice(_READ) * rng.choice((1, -1))
    x, y = min(point for point in _lattice(a) if point[0] > 0)
    steps = [
        Step(text=f"点$({x},{y})$を通るので、$y=ax^2$に$x={x}$、$y={y}$を代入する。", ops=("read_point",)),
        Step(str(y), rf"a\times{x}^2", ops=("substitute_point",)),
    ]
    if x > 1:
        steps += [Step(f"{x * x}a", str(y)), Step("a", _coef(a), f"両辺を${x * x}$でわる", ("divide",))]
    else:
        steps.append(Step("a", _coef(a)))
    steps.append(Step("y", _formula(a, "x^2"), ops=_fraction_op(a)))
    return Problem(QUADRATIC + "read", tuple(steps), (), _parabola(a, [(x, y)], True))


# 中1・比例と反比例

_BOX = (-6, 6), (-6, 6)


def _ray(a: Fraction, point, shown) -> Graph:
    return Graph((Fraction(0), a, Fraction(0)), ((0, 0), point), *_BOX, shown)


def _slope(rng: Random) -> Fraction | None:
    p, q = rng.choice([n for n in range(-5, 6) if n]), rng.randint(1, 5)
    return Fraction(p, q) if gcd(p, q) == 1 else None


def draw_proportional(rng: Random) -> Problem | None:
    a = _slope(rng)
    if a is None:
        return None
    x, y = a.denominator, a.numerator
    return Problem(PROPORTIONAL + "draw", (
        Step("y", _formula(a, "x"), ops=_fraction_op(a)),
        Step(text="比例のグラフは、原点を通る直線になる。"),
        Step(text=f"$x={x}$のとき$y={y}$なので、点$({x},{y})$を通る。", ops=("plot_slope",)),
        Step(text="原点とこの点を通る直線をひく。", ops=("draw_curve",)),
    ), (), _ray(a, (x, y), False))


def read_proportional(rng: Random) -> Problem | None:
    a = _slope(rng)
    if a is None:
        return None
    x, y = a.denominator, a.numerator
    steps = [Step(text=f"点$({x},{y})$を通るので、$y=ax$に$x={x}$、$y={y}$を代入する。", ops=("read_point",)),
             Step(str(y), rf"a\times{x}", ops=("substitute_point",))]
    if x > 1:
        steps += [Step(f"{x}a", str(y)), Step("a", _coef(a), f"両辺を${x}$でわる", ("divide",))]
    else:
        steps.append(Step("a", _coef(a)))
    steps.append(Step("y", _formula(a, "x"), ops=_fraction_op(a)))
    return Problem(PROPORTIONAL + "read", tuple(steps), (), _ray(a, (x, y), True))


def inverse_formula(a: int) -> str:
    return ("-" if a < 0 else "") + rf"\frac{{{abs(a)}}}{{x}}"


def _hyperbola(rng: Random, shown: bool, one: bool):
    """反比例の定数 a、通る点、グラフ。"""
    a = rng.choice((2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 18)) * rng.choice((1, -1))
    points = [(x, a // x) for x in range(-6, 7) if x and a % x == 0 and abs(a // x) <= 6]
    if one:
        points = [rng.choice(points)]
    return a, points, Graph((Fraction(0),) * 3, tuple(points), *_BOX, shown, Fraction(a))


def draw_inverse(rng: Random) -> Problem | None:
    a, points, graph = _hyperbola(rng, False, False)
    if len(points) < 4:
        return None
    return Problem(INVERSE + "draw", (
        Step("y", inverse_formula(a)),
        Step(text="$x$、$y$がともに整数になる点を、表にする。", table=tuple(points), ops=("make_table",)),
        Step(text="点をとり、なめらかな2つの曲線で結ぶ。軸とは交わらない。", ops=("draw_curve",) * 2),
    ), (), graph)


def read_inverse(rng: Random) -> Problem:
    a, ((x, y),), graph = _hyperbola(rng, True, True)
    bottom = str(x)
    steps = [Step(text=rf"点$({x},{y})$を通るので、$y=\dfrac{{a}}{{x}}$に$x={x}$、$y={y}$を代入する。", ops=("read_point",)),
             Step(str(y), rf"\frac{{a}}{{{bottom}}}", ops=("substitute_point",)),
             Step("a", rf"{y}\times" + (f"({x})" if x < 0 else f" {x}"), f"両辺に${x}$をかける", ("calculate",)),
             Step("a", str(a)), Step("y", inverse_formula(a))]
    return Problem(INVERSE + "read", tuple(steps), (), graph)
