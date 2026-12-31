"""1問がもつデータ。"""
from dataclasses import dataclass
from fractions import Fraction

from .expr import Number


@dataclass(frozen=True)
class Step:
    """途中式の1行。式、文章（text）、文章と表（table）、連立した式（system）のどれか。ops は、この行で行った操作の種類。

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

    @property
    def sides(self) -> tuple[str, ...]:
        """この行にあるすべての辺。"""
        return tuple(side for pair in self.system for side in pair) or (self.lhs, self.rhs)


@dataclass(frozen=True)
class Graph:
    """座標軸と方眼、y=ax^2+bx+c のグラフ。points は解答で印をつける点。

    shown が真なら、グラフを問題プリントにも載せる。
    """
    curve: tuple[Fraction, Fraction, Fraction]
    points: tuple[tuple[int, int], ...]
    x_range: tuple[int, int]
    y_range: tuple[int, int]
    shown: bool

    def at(self, x) -> Fraction:
        a, b, c = self.curve
        return a * x * x + b * x + c


@dataclass(frozen=True)
class Problem:
    """steps の先頭が問題の式、最後が答え。answers は解のすべて。"""
    type_id: str
    steps: tuple[Step, ...]
    answers: tuple[Number, ...]
    graph: Graph | None = None

    @property
    def key(self) -> str:
        # グラフの問題は関数の式で見分ける。式は、かく問題では先頭、読む問題では最後にある
        step = next(s for s in self.steps if s.lhs == "y") if self.graph else self.steps[0]
        return "=".join(step.sides)
