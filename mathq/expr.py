"""式を TeX で書くための道具と、根号を含む数。"""
from dataclasses import dataclass
from fractions import Fraction

DIGITS = [n for n in range(-9, 10) if n]
OR = r"\text{ または }"


def frac(n) -> str:
    """分数の大きさ。分母が1なら整数で書く。"""
    n = abs(Fraction(n))
    return str(n.numerator) if n.denominator == 1 else rf"\frac{{{n.numerator}}}{{{n.denominator}}}"


def plain(n) -> str:
    return ("-" if n < 0 else "") + frac(n)


def wrap(n) -> str:
    """式の途中に置く数。負の数だけかっこに入れる。"""
    return f"({plain(n)})" if n < 0 else plain(n)


def join_terms(*terms: tuple[int, str], fmt=lambda n: str(abs(n))) -> str:
    """(係数, 文字) の並びを式にする。係数0の項は書かない。"""
    out = ""
    for coef, var in terms:
        if coef:
            sign = "-" if coef < 0 else "+" if out else ""
            size = fmt(coef)
            out += sign + ("" if var and size == "1" else size) + var
    return out or "0"


def split_square(n: int) -> tuple[int, int]:
    """n = s*s*d となる、できるだけ大きい s と残りの d。"""
    s = next(s for s in range(int(n**0.5) + 1, 0, -1) if n % (s * s) == 0)
    return s, n // (s * s)


def root(n: int) -> str:
    """√n を、根号の中を簡単にして書く。"""
    s, d = split_square(n)
    return str(s) if d == 1 else ("" if s == 1 else str(s)) + rf"\sqrt{{{d}}}"


@dataclass(frozen=True)
class Surd:
    """a+b√d（a, b は分数、d は平方の因数をもたない2以上の整数、b は0でない）。"""
    a: Fraction
    b: Fraction
    d: int

    @staticmethod
    def make(a, b, d):
        return Surd(Fraction(a), Fraction(b), d) if b and d != 1 else Fraction(a + (b if d == 1 else 0))

    def _parts(self, other):
        if isinstance(other, Surd):
            if other.d != self.d:
                raise ValueError("根号の中が違う数の計算には対応していません")
            return other.a, other.b
        return other, 0

    def __add__(self, other):
        a, b = self._parts(other)
        return Surd.make(self.a + a, self.b + b, self.d)

    def __mul__(self, other):
        a, b = self._parts(other)
        return Surd.make(self.a * a + self.b * b * self.d, self.a * b + self.b * a, self.d)

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + -other

    def __rsub__(self, other):
        return -self + other

    def __truediv__(self, other):
        return self * (1 / Fraction(other))

    def __float__(self):
        return float(self.a) + float(self.b) * self.d**0.5

    __radd__ = __add__
    __rmul__ = __mul__


Number = Fraction | Surd


@dataclass(frozen=True)
class Roots:
    """根号の中が違ってもよい数。terms は (平方の因数をもたない d, √d の係数) の並びで、d=1 は有理数の部分。"""
    terms: tuple[tuple[int, Fraction], ...]

    @staticmethod
    def make(terms: dict):
        terms = tuple(sorted((d, Fraction(c)) for d, c in terms.items() if c))
        if not terms:
            return Fraction(0)
        return terms[0][1] if len(terms) == 1 and terms[0][0] == 1 else Roots(terms)

    @staticmethod
    def sqrt(n):
        n = Fraction(n)
        if n < 0:
            raise ValueError("根号の中が負の数です")
        s, d = split_square(n.numerator * n.denominator) if n else (0, 1)
        return Roots.make({d: Fraction(s, n.denominator)})

    @staticmethod
    def _terms(n):
        return n.terms if isinstance(n, Roots) else ((1, Fraction(n)),)

    def __add__(self, other):
        out = dict(self.terms)
        for d, c in self._terms(other):
            out[d] = out.get(d, 0) + c
        return Roots.make(out)

    def __mul__(self, other):
        out = {}
        for d, c in self.terms:
            for e, k in self._terms(other):
                s, rest = split_square(d * e)
                out[rest] = out.get(rest, 0) + c * k * s
        return Roots.make(out)

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + -other

    def __rsub__(self, other):
        return -self + other

    def __truediv__(self, other):
        return self * (1 / other)

    def __rtruediv__(self, other):
        if len(self.terms) != 1:
            raise ValueError("2つ以上の項をもつ分母には対応していません")
        (d, c), = self.terms
        return Roots(((d, 1 / (c * d)),)) * other

    def __float__(self):
        return sum(float(c) * d**0.5 for d, c in self.terms)

    __radd__ = __add__
    __rmul__ = __mul__


def square_root(n: Fraction) -> Number:
    if n < 0 or n.denominator != 1:
        raise ValueError("根号の中は0以上の整数だけに対応しています")
    s, d = split_square(int(n)) if n else (0, 1)
    return Surd.make(0, s, d)
