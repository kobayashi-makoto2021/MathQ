"""文字を使う計算（中1〜中3）と素因数分解。仕様は doc/12_型の仕様_文字式と平方根.md。

どの生成器も、数を無作為に選んで1問を返す。条件に合わない数なら None を返す。
"""
import re
from fractions import Fraction
from math import gcd, lcm
from random import Random

from .expr import DIGITS, join_terms, split_square, wrap
from .model import Problem, Step

PRIME = "calc.j1.prime_factor."
LETTERS = "calc.j1.letters."
RATIO = "calc.j1.proportion_eq."
EXPRESSIONS = "calc.j2.expressions."
REARRANGE = "calc.j2.rearrange."
EXPAND = "calc.j3.expand."
FACTORIZE = "calc.j3.factorize."
TIMES, DIV = r"\times ", r"\div "
_BIG = [n for n in DIGITS if abs(n) > 1]
_SMALL = [n for n in range(-6, 7) if n]
_SHORT = [n for n in range(-5, 6) if n]


def chain(type_id: str, first: str, rows, head: str = "", form: str = "") -> Problem:
    """式の値を変えずに書き直していく問題。rows は (式, 説明, 操作) の並び。前と同じ式の行は省く。"""
    steps = [Step(first)]
    for text, note, ops in rows:
        if text not in (steps[-1].rhs, steps[-1].lhs):
            steps.append(Step("", text, note, tuple(ops)))
    return Problem(type_id, tuple(steps), (), head=head, form=form)


def _collect(terms) -> list[tuple[int, str]]:
    """同類項をまとめる。並びは最初に出てきた順。"""
    out = {}
    for coef, var in terms:
        out[var] = out.get(var, 0) + coef
    return [(coef, var) for var, coef in out.items()]


def _gather(terms) -> list[tuple[int, str]]:
    """同類項が隣り合うように並べる。"""
    order = list(dict.fromkeys(var for _, var in terms))
    return sorted(terms, key=lambda term: order.index(term[1]))


def _simplify(terms, op: str = "combine") -> list[tuple]:
    """かっこをはずした式から答えまでの行。"""
    counts = [sum(var == other for _, other in terms) for var in dict.fromkeys(var for _, var in terms)]
    result = join_terms(*_collect(terms))
    return [(join_terms(*_gather(terms)), "同類項を集める", ("gather",)),
            (result, "", (op,) * sum(n > 1 for n in counts))]


def _times(k: int, terms) -> list[tuple[int, str]]:
    return [(k * coef, var) for coef, var in terms]


def _spread(k: str, terms) -> str:
    """k(a+b) を k×a+k×b と書く。"""
    return "+".join(f"{k}{TIMES}" + (f"({join_terms(t)})" if t[0] < 0 else join_terms(t)) for t in terms)


# 中1

def prime_factor(rng: Random) -> Problem | None:
    primes = sorted(rng.choice((2, 2, 2, 3, 3, 5, 7, 11, 13)) for _ in range(rng.randint(3, 6)))
    n = 1
    for p in primes:
        n *= p
    if n > 400 or len(set(primes)) == 1:
        return None
    rows, rest = [], n
    for i, p in enumerate(primes[:-1]):
        rows.append((TIMES.join(map(str, primes[:i + 1] + [rest // p])), rf"${rest}\div{p}={rest // p}$", ("calculate",)))
        rest //= p
    powers = [(p, primes.count(p)) for p in dict.fromkeys(primes)]
    rows.append((TIMES.join(f"{p}^{k}" if k > 1 else str(p) for p, k in powers), "同じ数の積を累乗で書く", ()))
    return chain(PRIME + "factor", str(n), rows, form="primes")


def _two_sums(rng: Random, type_id: str, names) -> Problem | None:
    """(ax+b)±(cx+d)"""
    first = [(rng.choice(DIGITS), var) for var in names]
    second = [(rng.choice(DIGITS), var) for var in names]
    sign = rng.choice((1, -1))
    terms = first + _times(sign, second)
    if any(coef == 0 for coef, _ in _collect(terms)):
        return None
    return chain(type_id, f"({join_terms(*first)}){'+' if sign > 0 else '-'}({join_terms(*second)})",
                 [(join_terms(*terms), "かっこをはずす", ("open_sign",) * 2)] + _simplify(terms))


def letters_add(rng: Random) -> Problem | None:
    return _two_sums(rng, LETTERS + "add_subtract", ("x", ""))


def _one_product(rng: Random, type_id: str, names) -> Problem | None:
    """a(bx+c) か (bx+c)÷a"""
    k, terms = rng.choice(_BIG), [(rng.choice(DIGITS), var) for var in names]
    if rng.random() < 0.5:
        return chain(type_id, f"{k}({join_terms(*terms)})", [
            (_spread(str(k) if k > 0 else f"({k})", terms), "両方にかける", ("expand",)),
            (join_terms(*_times(k, terms)), "", ("calculate",) * 2)])
    big = _times(k, terms)
    parts = "".join(("-" if c * k < 0 else "+" if i else "") + rf"\frac{{{join_terms((abs(c), var))}}}{{{abs(k)}}}"
                    for i, (c, var) in enumerate(big))
    return chain(type_id, f"({join_terms(*big)}){DIV}{wrap(k)}", [
        (parts, f"両方を${k}$でわる", ("expand",)), (join_terms(*terms), "約分する", ("reduce",) * 2)])


def letters_multiply(rng: Random) -> Problem | None:
    return _one_product(rng, LETTERS + "multiply", ("x", ""))


def _two_products(rng: Random, type_id: str, names, head: str = "", after=None) -> Problem | None:
    """a(bx+c)±d(ex+f)。after は、整理した式に続ける行を作る関数。"""
    a, d = rng.randint(2, 6), rng.choice(_SMALL[:5] + _SMALL[7:])
    first = [(rng.choice(_SMALL), var) for var in names]
    second = [(rng.choice(_SMALL), var) for var in names]
    terms = _times(a, first) + _times(d, second)
    result = _collect(terms)
    if any(coef == 0 for coef, _ in result):
        return None
    return chain(type_id, f"{a}({join_terms(*first)}){d:+d}({join_terms(*second)})",
                 [(join_terms(*terms), "かっこをはずす", ("expand",) * 2)] + _simplify(terms)
                 + (after(result) if after else []), head)


def letters_combined(rng: Random) -> Problem | None:
    return _two_products(rng, LETTERS + "combined", ("x", ""))


def letters_value(rng: Random) -> Problem | None:
    x, a, b = rng.choice([n for n in DIGITS if n != 1]), rng.choice(DIGITS), rng.choice(DIGITS)
    head = f"$x={x}$のとき、"
    if rng.random() < 0.5:
        if abs(a) == 1:
            return None
        rows = [(f"{a}{TIMES}{wrap(x)}{b:+d}", f"$x={x}$を代入する", ("substitute_value",)),
                (f"{a * x}{b:+d}", "", ("calculate",)), (str(a * x + b), "", ("calculate",))]
        return chain(LETTERS + "value", join_terms((a, "x"), (b, "")), rows, head)
    a = rng.choice((1, -1, 2, -2, 3, -3))
    lead = {1: "", -1: "-"}.get(a, f"{a}{TIMES}")
    rows = [(f"{lead}{wrap(x)}^2{b:+d}", f"$x={x}$を代入する", ("substitute_value",)),
            (f"{lead}{x * x}{b:+d}", "累乗を計算する", ("calculate",)),
            (f"{a * x * x}{b:+d}", "", ("calculate",) * (abs(a) > 1)), (str(a * x * x + b), "", ("calculate",))]
    return chain(LETTERS + "value", join_terms((a, "x^2"), (b, "")), rows, head) if abs(a * x * x) <= 100 else None


def proportion(rng: Random) -> Problem | None:
    """a:b=c:d。x は4つのどこかに入る。"""
    p, q = rng.randint(1, 9), rng.randint(2, 9)
    m, n = rng.sample(range(1, 7), 2)
    if p == q or gcd(p, q) > 1:
        return None
    values = [p * m, q * m, p * n, q * n]
    if rng.random() < 0.5:
        values = values[2:] + values[:2]
    place = rng.randrange(4)
    x = values[place]
    add = rng.choice(DIGITS) if rng.random() < 0.3 else 0
    if x < 2 or x - add < 1 or max(values) > 40:
        return None
    x -= add
    texts = [str(v) for v in values]
    inside = join_terms((1, "x"), (add, ""))
    texts[place] = f"({inside})" if add else "x"
    partner = values[3 - place]
    others = [v for i, v in enumerate(values) if i not in (place, 3 - place)]
    product = others[0] * others[1]
    if partner == 1:
        return None
    steps = [Step(f"{texts[0]}:{texts[1]}", f"{texts[2]}:{texts[3]}"),
             Step(f"{texts[place]}{TIMES}{partner}", f"{others[0]}{TIMES}{others[1]}",
                  "外側の積＝内側の積", ("cross_multiply",))]
    if add:
        steps += [Step(f"{partner}x{add * partner:+d}", str(product), "かっこをはずす", ("expand",)),
                  Step(f"{partner}x", f"{product}{-add * partner:+d}", f"${add * partner}$を移項する", ("transpose",))]
    steps += [Step(f"{partner}x", str(partner * x), "", ("calculate",)),
              Step("x", str(x), f"両辺を${partner}$でわる", ("divide",))]
    return Problem(RATIO + "solve", tuple(steps), (Fraction(x),))


# 中2

def expressions_add(rng: Random) -> Problem | None:
    return _two_sums(rng, EXPRESSIONS + "add_subtract", ("x", "y"))


def expressions_multiply(rng: Random) -> Problem | None:
    make = _one_product if rng.random() < 0.4 else _two_products
    return make(rng, EXPRESSIONS + "multiply", ("x", "y"))


def expressions_fraction(rng: Random) -> Problem | None:
    m, n = rng.sample(range(2, 7), 2)
    first, second = ([(rng.randint(1, 5), "x"), (rng.choice(_SMALL), "y")] for _ in range(2))
    sign, size = rng.choice((1, -1)), lcm(m, n)
    if size > 20 or gcd(m, *(c for c, _ in first)) > 1 or gcd(n, *(c for c, _ in second)) > 1:
        return None
    p, q = size // m, size // n * sign
    terms = _times(p, first) + _times(q, second)
    result = _collect(terms)
    if any(coef == 0 for coef, _ in result):
        return None

    def over(top, bottom):
        return rf"\frac{{{top}}}{{{bottom}}}"

    a, b = join_terms(*first), join_terms(*second)
    mark = "+" if sign > 0 else "-"
    joined = (f"{p}({a})" if p > 1 else a) + mark + (f"{abs(q)}({b})" if abs(q) > 1 else f"({b})" if sign < 0 else b)
    rows = [(over(joined, size), "通分する", ("common_denominator",)),
            (over(join_terms(*terms), size), "かっこをはずす", ("expand",) * ((p > 1) + (q != 1))),
            (over(join_terms(*_gather(terms)), size), "同類項を集める", ("gather",)),
            (over(join_terms(*result), size), "", ("combine",) * 2)]
    common = gcd(size, *(c for c, _ in result))
    if common > 1:
        small = join_terms(*((c // common, var) for c, var in result))
        rows.append((over(small, size // common) if size > common else small, "約分する", ("reduce",)))
    return chain(EXPRESSIONS + "fraction", f"{over(a, m)}{mark}{over(b, n)}", rows)


def _mono(coef: int, i: int, j: int) -> str:
    """coef x^i y^j"""
    letters = "".join(name + (f"^{k}" if k > 1 else "") for name, k in (("x", i), ("y", j)) if k)
    return join_terms((coef, letters))


def expressions_monomial(rng: Random) -> Problem | None:
    """単項式の積と商。A×B、A÷B、A×B÷C、(ax)^2×B。"""
    def pick():
        return rng.choice(_SMALL), rng.randint(0, 2), rng.randint(0, 2)

    def show(m, first=False):
        return _mono(*m) if first or m[0] > 0 else f"({_mono(*m)})"

    a, b, c = pick(), pick(), pick()
    kind = rng.choice(("times", "divide", "mixed", "power"))
    if any(i + j == 0 for _, i, j in (a, b, c)):
        return None
    type_id = EXPRESSIONS + "monomial"
    if kind == "power":
        k, i, j = a
        if abs(k) == 1 or i + j != 1:
            return None
        square = (k * k, 2 * i, 2 * j)
        rows = [(f"{_mono(*square)}{TIMES}{show(b)}", "累乗を計算する", ("expand_power",)),
                (_mono(square[0] * b[0], square[1] + b[1], square[2] + b[2]), "", ("multiply_monomial",))]
        return chain(type_id, f"({_mono(*a)})^2{TIMES}{show(b)}", rows)
    if kind == "times":
        rest = [_mono(1, *m[1:]) for m in (a, b)]
        rows = [(f"{a[0]}{TIMES}{wrap(b[0])}{TIMES}{rest[0]}{TIMES}{rest[1]}", "数と文字を分ける", ()),
                (_mono(a[0] * b[0], a[1] + b[1], a[2] + b[2]), "", ("multiply_monomial",))]
        return chain(type_id, f"{show(a, True)}{TIMES}{show(b)}", rows) if abs(a[0]) > 1 else None
    tops, bottom = ([a, b], c) if kind == "mixed" else ([a], b)
    coef, i, j = tops[0]
    for m in tops[1:]:
        coef, i, j = coef * m[0], i + m[1], j + m[2]
    if kind == "divide":  # わり切れるように、わられる数を作り直す
        coef *= bottom[0]
        i, j = i + bottom[1], j + bottom[2]
        tops = [(coef, i, j)]
    if coef % bottom[0] or i < bottom[1] or j < bottom[2] or abs(coef) > 60 or abs(bottom[0]) == 1:
        return None
    result = coef // bottom[0], i - bottom[1], j - bottom[2]
    first = show(tops[0], True) + "".join(TIMES + show(m) for m in tops[1:]) + DIV + show(bottom)
    top = TIMES.join(_mono(abs(k), *rest) for k, *rest in tops)
    rows = [(("-" if result[0] < 0 else "") + rf"\frac{{{top}}}{{{_mono(abs(bottom[0]), *bottom[1:])}}}",
             "わる式を分母にする", ("decide_sign",)),
            (_mono(*result), "約分する", ("reduce",) + ("multiply_monomial",) * (len(tops) - 1))]
    return chain(type_id, first, rows)


def expressions_value(rng: Random) -> Problem | None:
    x, y = rng.choice(_SMALL), rng.choice(_SMALL)

    def put(result):
        (a, _), (b, _) = result
        text = f"{a}{TIMES}{wrap(x)}" if abs(a) > 1 else str(a * x) if a > 0 else f"-{wrap(x)}"
        text += ("+" if b > 0 else "-") + (f"{abs(b)}{TIMES}" if abs(b) > 1 else "") + wrap(y)
        return [(text, "数を代入する", ("substitute_value",) * 2),
                (f"{a * x}{b * y:+d}", "", ("calculate",) * 2), (str(a * x + b * y), "", ("calculate",))]

    problem = _two_products(rng, EXPRESSIONS + "value", ("x", "y"), f"$x={x}$、$y={y}$のとき、", put)
    return problem if problem and max(map(int, re.findall(r"\d+", "".join(s.rhs for s in problem.steps)))) <= 100 else None


def rearrange(rng: Random) -> Problem | None:
    """等式の変形。問題の行の説明に、解く文字を〔 〕で書く。"""
    def ask(name):
        return f"〔${name}$〕"

    def problem(*steps):
        return Problem(REARRANGE + "solve_for", steps, ())

    k = rng.randint(2, 6)
    kind = rng.choice(("line", "line", "line", "product", "mean", "around"))
    if kind == "line":
        a, b, c = rng.choice(DIGITS), rng.randint(1, 9), rng.choice(DIGITS) * rng.randint(1, 3)
        if gcd(a, b, c) > 1:
            return None
        top = join_terms((-a, "x"), (c, ""))
        steps = [Step(join_terms((a, "x"), (b, "y")), str(c), ask("y")),
                 Step(join_terms((b, "y")), top, f"${join_terms((a, 'x'))}$を移項する", ("transpose",))]
        if b > 1:
            split = a % b == 0 and c % b == 0
            steps.append(Step("y", join_terms((-a // b, "x"), (c // b, "")) if split else rf"\frac{{{top}}}{{{b}}}",
                              f"両辺を${b}$でわる", ("divide",)))
        return problem(*steps)
    left, p, q = rng.choice((("S", "a", "h"), ("V", "a", "b"), ("m", "a", "b"), ("c", "a", "b"), ("z", "x", "y")))
    if rng.random() < 0.5:
        p, q = q, p
    both = "".join(sorted((p, q)))
    total = "+".join(sorted((p, q)))
    if kind == "product":
        return problem(Step(left, rf"\frac{{1}}{{{k}}}{both}", ask(p)),
                       Step(rf"\frac{{1}}{{{k}}}{both}", left, "左辺と右辺を入れかえる"),
                       Step(both, f"{k}{left}", f"両辺に${k}$をかける", ("clear_fraction",)),
                       Step(p, rf"\frac{{{k}{left}}}{{{q}}}", f"両辺を${q}$でわる", ("divide",)))
    if kind == "mean":
        return problem(Step(left, rf"\frac{{{total}}}{{{k}}}", ask(p)),
                       Step(rf"\frac{{{total}}}{{{k}}}", left, "左辺と右辺を入れかえる"),
                       Step(total, f"{k}{left}", f"両辺に${k}$をかける", ("clear_fraction",)),
                       Step(p, f"{k}{left}-{q}", f"${q}$を移項する", ("transpose",)))
    return problem(Step(left, f"{k}({total})", ask(p)),
                   Step(f"{k}({total})", left, "左辺と右辺を入れかえる"),
                   Step(total, rf"\frac{{{left}}}{{{k}}}", f"両辺を${k}$でわる", ("divide",)),
                   Step(p, rf"\frac{{{left}}}{{{k}}}-{q}", f"${q}$を移項する", ("transpose",)))


# 中3

def expand_monomial(rng: Random) -> Problem | None:
    k, a, b = rng.choice(_BIG), rng.choice(DIGITS), rng.choice(DIGITS)
    other = rng.choice(("", "y"))
    terms = [(a, "x"), (b, other)]
    wide = [(k * a, "x^2"), (k * b, "x" + other)]
    outer = join_terms((k, "x"))
    if rng.random() < 0.6:
        return chain(EXPAND + "monomial", f"{outer}({join_terms(*terms)})", [
            (_spread(outer if k > 0 else f"({outer})", terms), "順にかける", ("expand",)),
            (join_terms(*wide), "", ("multiply_monomial",) * 2)])
    parts = "".join(("-" if c * k < 0 else "+" if i else "") + rf"\frac{{{join_terms((abs(c), var))}}}{{{abs(k)}x}}"
                    for i, (c, var) in enumerate(wide))
    return chain(EXPAND + "monomial", f"({join_terms(*wide)}){DIV}" + (outer if k > 0 else f"({outer})"), [
        (parts, f"両方を${outer}$でわる", ("expand",)), (join_terms(*terms), "約分する", ("reduce",) * 2)])


def expand_product(rng: Random) -> Problem | None:
    """(ax+b)(cx+d) か (x+a)(y+b)"""
    b, d = rng.choice(DIGITS), rng.choice(DIGITS)
    if rng.random() < 0.3:
        terms = [(1, "xy"), (d, "x"), (b, "y"), (b * d, "")]
        return chain(EXPAND + "product", f"({join_terms((1, 'x'), (b, ''))})({join_terms((1, 'y'), (d, ''))})", [
            (rf"x{TIMES}y+x{TIMES}{wrap(d)}{'+' if b > 0 else '-'}{abs(b)}{TIMES}y{'+' if b > 0 else '-'}{abs(b)}{TIMES}{wrap(d)}",
             "", ("expand_product",)), (join_terms(*terms), "", ("calculate",))])
    a, c = rng.randint(1, 4), rng.randint(1, 4)
    if a * c == 1 or a * d + b * c == 0:
        return None
    terms = [(a * c, "x^2"), (a * d, "x"), (b * c, "x"), (b * d, "")]
    return chain(EXPAND + "product", f"({join_terms((a, 'x'), (b, ''))})({join_terms((c, 'x'), (d, ''))})", [
        (join_terms(*terms), "順にかける", ("expand_product",)), (join_terms(*_collect(terms)), "", ("combine",))])


def _formula_row(k: int, a: int, b: int) -> tuple[str, str]:
    """(kx+a)(kx+b) の問題の式と、乗法公式に当てはめた式。"""
    x, size = join_terms((k, "x")), abs(a)
    square = "x^2" if k == 1 else f"({x})^2"
    if a == b:
        return (f"({join_terms((k, 'x'), (a, ''))})^2",
                f"{square}{'+' if a > 0 else '-'}2{TIMES}{size}{TIMES}{x}+{size}^2")
    first = f"({join_terms((k, 'x'), (a, ''))})({join_terms((k, 'x'), (b, ''))})"
    if a == -b:
        return first, f"{square}-{size}^2"
    return first, f"{square}+({a}{b:+d}){TIMES}{x}{'+' if a > 0 else '-'}{size}{TIMES}{wrap(b)}"


def _quadratic(k: int, a: int, b: int) -> list[tuple[int, str]]:
    return [(k * k, "x^2"), (k * (a + b), "x"), (a * b, "")]


def expand_formula(rng: Random) -> Problem | None:
    k = rng.choice((1, 1, 1, 2, 3))
    a = rng.choice(DIGITS)
    b = rng.choice((a, -a, rng.choice(DIGITS), rng.choice(DIGITS)))
    if gcd(k, a) > 1 or gcd(k, b) > 1:
        return None
    first, row = _formula_row(k, a, b)
    return chain(EXPAND + "formula", first, [
        (row, "公式を使う", ("use_formula",)),
        (join_terms(*_quadratic(k, a, b)), "", ("calculate",) * (1 if a == -b else 2))])


def expand_combined(rng: Random) -> Problem | None:
    a, c = rng.choice(_SHORT), rng.choice(_SHORT)
    b, d = rng.choice((a, -a, rng.choice(_SHORT))), rng.choice((c, -c, rng.choice(_SHORT)))
    sign = rng.choice((1, -1))
    left, right = _quadratic(1, a, b), _quadratic(1, c, d)
    terms = [t for t in left + _times(sign, right) if t[0]]
    result = [t for t in _collect(terms) if t[0]]
    if len(result) < 2:
        return None
    mark = "+" if sign > 0 else "-"
    return chain(EXPAND + "combined", f"{_formula_row(1, a, b)[0]}{mark}{_formula_row(1, c, d)[0]}", [
        (f"{join_terms(*left)}{mark}({join_terms(*right)})", "展開する", ("use_formula",) * 2),
        (join_terms(*terms), "かっこをはずす", ("open_sign",)),
        (join_terms(*_gather(terms)), "同類項を集める", ("gather",)),
        (join_terms(*result), "", ("combine",) * 2)])


def factorize_common(rng: Random) -> Problem | None:
    k, a, b = rng.randint(1, 6), rng.randint(1, 7), rng.choice(DIGITS)
    outer, inner = rng.choice((("x", ("x", "")), ("x", ("x", "y")), ("xy", ("x", "")), ("", ("x", "y")), ("x", ("y", "z"))))
    if gcd(a, b) > 1 or (not outer and k == 1):
        return None
    common = join_terms((k, outer))
    whole = [(k * c, {"xx": "x^2", "xyx": "x^2y"}.get(outer + v, outer + v)) for c, v in ((a, inner[0]), (b, inner[1]))]
    row = (f"{common}{TIMES}{join_terms((a, inner[0]))}{'+' if b > 0 else '-'}"
           f"{common}{TIMES}{join_terms((abs(b), inner[1]))}")
    return chain(FACTORIZE + "common", join_terms(*whole), [
        (row, f"共通な因数は${common}$", ("find_common",)),
        (f"{common}({join_terms((a, inner[0]), (b, inner[1]))})", "かっこの外にくくり出す", ("common_factor",))],
        form="factored")


def _factor_rows(k: int, a: int, b: int) -> tuple[str, str, str]:
    """(kx+a)(kx+b) を展開した式から因数分解するときの、途中の式、説明、答え。"""
    first, row = _formula_row(k, a, b)
    if a == b or a == -b:
        return row, "公式の形にする", first
    return f"x^2+({a}{b:+d})x{'+' if a > 0 else '-'}{abs(a)}{TIMES}{wrap(b)}", f"和${a + b}$、積${a * b}$", first


def factorize_formula(rng: Random) -> Problem | None:
    k, a = rng.choice((1, 1, 1, 2, 3)), rng.choice(DIGITS)
    b = rng.choice((a, -a) if k > 1 else (a, -a, rng.choice(DIGITS), rng.choice(DIGITS), rng.choice(DIGITS)))
    if gcd(k, a) > 1:
        return None
    a, b = (abs(a), -abs(a)) if a == -b else sorted((a, b), reverse=True)
    row, note, answer = _factor_rows(k, a, b)
    return chain(FACTORIZE + "formula", join_terms(*_quadratic(k, a, b)), [
        (row, note, ("find_pair",)), (answer, "", ("use_formula",))], form="factored")


def factorize_combined(rng: Random) -> Problem | None:
    k, a = rng.choice((-3, -2, 2, 3, 4, 5)), rng.choice(_SMALL)
    b = rng.choice((a, -a, rng.choice(_SMALL), rng.choice(_SMALL)))
    a, b = (abs(a), -abs(a)) if a == -b else sorted((a, b), reverse=True)
    inside = _quadratic(1, a, b)
    row, note, answer = _factor_rows(1, a, b)
    return chain(FACTORIZE + "combined", join_terms(*_times(k, inside)), [
        (f"{k}({join_terms(*inside)})", f"${k}$でくくる", ("common_factor",)),
        (f"{k}({row})", note, ("find_pair",)), (f"{k}{answer}", "", ("use_formula",))], form="factored")
