"""中3・平方根。仕様は doc/12_型の仕様_文字式と平方根.md。"""
from math import gcd
from random import Random

from .algebra import DIV, TIMES, chain
from .expr import join_terms, root, split_square, wrap
from .model import Problem

PREFIX = "calc.j3.square_root."
_INSIDE = [2, 3, 5, 6, 7, 10, 11, 13, 14, 15]


def _sqrt(n) -> str:
    return rf"\sqrt{{{n}}}"


def _taken_out(n: int) -> str:
    """√n を √(s^2×d) の形で書く。"""
    s, d = split_square(n)
    return _sqrt(rf"{s}^2" + (f"{TIMES}{d}" if d > 1 else ""))


def simplify(rng: Random) -> Problem | None:
    s, d = rng.randint(2, 12), rng.choice(_INSIDE)
    n = s * s * d
    if n > 500:
        return None
    return chain(PREFIX + "simplify", _sqrt(n), [
        (_taken_out(n), f"${n}$から平方の数をさがす", ("find_square",)), (root(n), "", ("simplify_root",))])


def multiply_divide(rng: Random) -> Problem | None:
    a, b = rng.randint(2, 30), rng.randint(2, 30)
    p, q = (rng.choice((1, 1, 2, 3, -1, -2)) for _ in range(2))
    if split_square(a)[0] > 1 or split_square(b)[0] > 1:
        return None
    type_id = PREFIX + "multiply_divide"

    def show(k, n):
        return join_terms((k, _sqrt(n)))

    if rng.random() < 0.5:
        s, d = split_square(a * b)
        k = p * q
        if a * b > 200 or abs(k * s) > 40 or a == b:
            return None
        lead = {1: "", -1: "-"}.get(k, f"{k}{TIMES}")
        rows = [(f"{lead}{_sqrt(f'{a}{TIMES}{b}')}", "根号の中どうしをかける", ("calculate",))]
        if s > 1:
            rows += [(f"{lead}{s}" + (f"{TIMES}{_sqrt(d)}" if d > 1 else ""), "根号の中を簡単にする", ("simplify_root",)),
                     (join_terms((k * s, _sqrt(d) if d > 1 else "")), "", ("calculate",))]
        else:
            rows.append((join_terms((k, _sqrt(d))), "", ()))
        return chain(type_id, show(p, a) + TIMES + (f"({show(q, b)})" if q < 0 else show(q, b)), rows)
    n = a * b
    s, d = split_square(a)
    if n > 200:
        return None
    sign = "-" if q < 0 else ""
    return chain(type_id, _sqrt(n) + DIV + (f"(-{_sqrt(b)})" if q < 0 else _sqrt(b)), [
        (sign + _sqrt(rf"\frac{{{n}}}{{{b}}}"), "根号の中どうしをわる", ("calculate",)),
        (sign + root(a), "約分する", ("reduce",))])


def rationalize(rng: Random) -> Problem | None:
    a, k, b = rng.randint(1, 12), rng.choice((1, 1, 2, 3)), rng.choice(_INSIDE[:6])
    top, bottom = _sqrt(b), k * b
    below = join_terms((k, _sqrt(b)))
    value = a / bottom
    rows = [(rf"\frac{{{a}{TIMES}{top}}}{{{below}{TIMES}{top}}}", f"分母、分子に${top}$をかける", ("rationalize",)),
            (rf"\frac{{{join_terms((a, top))}}}{{{bottom}}}", "", ("calculate",))]
    g = gcd(a, bottom)
    if k > 1 and gcd(a, k) > 1:
        return None
    if g > 1:
        small = join_terms((a // g, top))
        rows.append((small if g == bottom else rf"\frac{{{small}}}{{{bottom // g}}}", "約分する", ("reduce",)))
    return chain(PREFIX + "rationalize", rf"\frac{{{a}}}{{{below}}}", rows) if value < 7 else None


def add_subtract(rng: Random) -> Problem | None:
    """√12+√27-√3。根号の中は、整理すると1種類か2種類。"""
    kinds = rng.sample(_INSIDE[:5], rng.choice((1, 1, 2)))
    terms = [(rng.choice((1, -1)) if i else 1, rng.randint(1, 5), rng.choice(kinds)) for i in range(rng.choice((2, 3)))]
    if {d for *_, d in terms} != set(kinds) or all(s == 1 for _, s, _ in terms) or len(terms) == len(kinds):
        return None
    if len({(s, d) for _, s, d in terms}) < len(terms):
        return None
    total = {}
    for sign, s, d in terms:
        total[d] = total.get(d, 0) + sign * s
    if 0 in total.values():
        return None
    first = join_terms(*((sign, _sqrt(s * s * d)) for sign, s, d in terms))
    plain = join_terms(*((sign * s, _sqrt(d)) for sign, s, d in terms))
    return chain(PREFIX + "add_subtract", first, [
        (plain, "根号の中を簡単にする", ("simplify_root",) * sum(s > 1 for _, s, _ in terms)),
        (join_terms(*((c, _sqrt(d)) for d, c in total.items())), "同じ根号をまとめる", ("combine",) * len(total))])


def expand(rng: Random) -> Problem | None:
    """乗法公式を使う計算。"""
    a, b = rng.sample(_INSIDE[:5], 2)
    kind = rng.choice(("square", "difference", "numbers", "distribute"))
    ra, rb = _sqrt(a), _sqrt(b)
    type_id = PREFIX + "expand"
    if kind == "square":
        mark = rng.choice("+-")
        number = rng.random() < 0.4
        second, square = (str(b), b * b) if number else (rb, b)
        inside = 1 if number else split_square(a * b)[0]
        if inside > 1:
            return None
        cross = f"{2 * b}{ra}" if number else f"2{_sqrt(a * b)}"
        return chain(type_id, f"({ra}{mark}{second})^2", [
            (f"({ra})^2{mark}2{TIMES}{second}{TIMES}{ra}+" + (f"{b}^2" if number else f"({rb})^2"),
             "公式を使う", ("use_formula",)),
            (f"{a}{mark}{cross}+{square}", "", ("calculate",) * 3),
            (f"{a + square}{mark}{cross}", "", ("combine",))])
    if kind == "difference":
        return chain(type_id, f"({ra}+{rb})({ra}-{rb})", [
            (f"({ra})^2-({rb})^2", "公式を使う", ("use_formula",)),
            (f"{a}-{b}", "", ("calculate",) * 2), (str(a - b), "", ("calculate",))])
    p, q = rng.choice([n for n in range(-6, 7) if n]), rng.choice([n for n in range(-6, 7) if n])
    if kind == "numbers":
        if p + q == 0 or p == q or a + p * q == 0:
            return None
        middle = join_terms((p + q, ra))
        signed = middle if p + q < 0 else "+" + middle
        return chain(type_id, f"({ra}{p:+d})({ra}{q:+d})", [
            (f"({ra})^2+({p}{q:+d}){ra}{'+' if p > 0 else '-'}{abs(p)}{TIMES}{wrap(q)}", "公式を使う", ("use_formula",)),
            (f"{a}{signed}{p * q:+d}", "", ("calculate",) * 3),
            (f"{a + p * q}{signed}", "", ("combine",))])
    if split_square(a * b)[0] > 1:
        return None
    return chain(type_id, f"{ra}({rb}{p:+d})", [
        (f"{ra}{TIMES}{rb}{'+' if p > 0 else '-'}{ra}{TIMES}{abs(p)}", "かっこをはずす", ("expand",)),
        (join_terms((1, _sqrt(a * b)), (p, ra)), "", ("calculate",) * 2)])
