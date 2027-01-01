"""1問がもつデータ。"""
from dataclasses import dataclass
from fractions import Fraction

from .expr import Number


@dataclass(frozen=True)
class Step:
    """途中式の1行。式、文章（text）、文章と表（table）、連立した式（system）のどれか。ops は、この行で行った操作の種類。

    計算の問題では、先頭の行は lhs だけ、続く行は rhs だけをもつ。
    note_above は、式が長く、説明を右に置けないときに使う。
    """
    lhs: str = ""
    rhs: str = ""
    note: str = ""
    ops: tuple[str, ...] = ()
    note_above: bool = False
    text: str = ""
    table: tuple[tuple[int, int], ...] = ()
    system: tuple[tuple[str, str], ...] = ()
    marks: str = ""  # system の式に付ける番号
    unit: str = ""  # 答えに付ける単位

    @property
    def sides(self) -> tuple[str, ...]:
        """この行にあるすべての辺。"""
        return tuple(side for pair in self.system for side in pair) or tuple(filter(None, (self.lhs, self.rhs)))


@dataclass(frozen=True)
class Graph:
    """座標軸と方眼、y=ax^2+bx+c のグラフ。points は解答で印をつける点。

    shown が真なら、グラフを問題プリントにも載せる。inverse が0でなければ、反比例 y=inverse/x のグラフ。
    """
    curve: tuple[Fraction, Fraction, Fraction]
    points: tuple[tuple[int, int], ...]
    x_range: tuple[int, int]
    y_range: tuple[int, int]
    shown: bool
    inverse: Fraction = Fraction(0)

    def at(self, x) -> Fraction:
        if self.inverse:
            return self.inverse / Fraction(x)
        a, b, c = self.curve
        return a * x * x + b * x + c

    @property
    def coefficient(self) -> Fraction:
        """比例、反比例、y=ax^2 の a。"""
        return self.inverse or self.curve[0] or self.curve[1]


@dataclass(frozen=True)
class Figure:
    """図形。measures は、図に書いた角度と長さ。検算で、座標から測った値と比べる。

    measures の1つは ("angle", 頂点, 点, 点, 書いた値) か ("length", 点, 点, 書いた値)。
    """
    tikz: tuple[str, ...]
    measures: tuple[tuple, ...] = ()


@dataclass(frozen=True)
class Problem:
    """steps の先頭が問題の式、最後が答え。answers は解のすべて。"""
    type_id: str
    steps: tuple[Step, ...]
    answers: tuple[Number, ...]
    graph: Graph | None = None
    head: str = ""  # 問題の条件を示す文章
    form: str = ""  # 答えの形。factored（因数分解した式）、primes（素因数の積）、空なら整理した式
    env: tuple[tuple[str, object], ...] = ()  # 途中式に出てくる文字の値
    formula: str = ""  # 関数の問題で、x で表した y の式
    figure: Figure | None = None

    @property
    def is_calculation(self) -> bool:
        """方程式ではなく、式の値を求める問題か。"""
        return bool(self.steps[0].lhs and not self.steps[0].rhs and not self.is_words)

    @property
    def is_words(self) -> bool:
        """文章や図で条件を示し、文章と式で答える問題か。"""
        return bool(self.figure or self.formula or (self.head and self.steps[0].text))

    @property
    def key(self) -> str:
        # グラフの問題は関数の式で見分ける。式は、かく問題では先頭、読む問題では最後にある
        step = next(s for s in self.steps if s.lhs == "y") if self.graph else self.steps[0]
        if self.is_words:
            return self.head + "".join(self.figure.tikz if self.figure else ())
        return self.head + "=".join(step.sides)
