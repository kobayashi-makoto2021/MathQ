"""作れる型の一覧。並びは、階段にするときの易しい順。"""
from collections.abc import Callable
from dataclasses import dataclass
from random import Random

from . import graph, linear_eq, quadratic_eq, simultaneous_eq
from .model import Problem


@dataclass(frozen=True)
class TypeInfo:
    id: str
    grade: str
    unit: str
    instruction: str
    name: str
    example: str
    helps_with: str
    page_limit: int  # A4 1枚に収まる問題数
    generate: Callable[[Random], Problem | None]

    def public(self) -> dict:
        return {k: getattr(self, k) for k in
                ("id", "grade", "unit", "instruction", "name", "example", "helps_with", "page_limit")}


def _linear(name, title, page_limit, example, helps_with):
    return TypeInfo(linear_eq.PREFIX + name, "中1", "一次方程式", "次の方程式を解きなさい。",
                    title, example, helps_with, page_limit, getattr(linear_eq, name))



def _quadratic(name, title, page_limit, example, helps_with):
    return TypeInfo(quadratic_eq.PREFIX + name, "中3", "二次方程式", "次の方程式を解きなさい。",
                    title, example, helps_with, page_limit, getattr(quadratic_eq, name))



def _simultaneous(name, title, page_limit, example, helps_with):
    return TypeInfo(simultaneous_eq.PREFIX + name, "中2", "連立方程式", "次の連立方程式を解きなさい。",
                    title, example, helps_with, page_limit, getattr(simultaneous_eq, name))


TYPES = {t.id: t for t in (
    _linear("one_step", "移項が1回", 16, "x+3=7", "移項の意味がつかめていない"),
    _linear("two_step", "移項してわる", 12, "2x+3=11", "移項とわり算の順番に迷う"),
    _linear("both_sides", "両辺に文字がある", 12, "5x-4=2x+5", "移項で符号を間違える"),
    _linear("decimal", "小数を含む", 8, "0.2x+0.3=0.7",
            "小数を見ると手が止まる。整数の項に10をかけ忘れる"),
    _linear("paren", "かっこを含む", 10, "3(x-2)=x+4", "かっこの後ろの項にかけ忘れる"),
    _linear("fraction", "分数を含む", 6, r"\frac{2x-1}{3}=\frac{x+2}{2}",
            "分母をはらうときに、かっこを付け忘れる"),
    _simultaneous("add_subtract", "加減法（そのまま）", 6, "3x+2y=16, x-2y=-8", "たすかひくかを迷う。ひくときに符号を間違える"),
    _simultaneous("substitute", "代入法", 6, "y=2x-1, 3x+2y=12", "代入するときに、かっこを付け忘れる"),
    _simultaneous("multiply_one", "加減法（片方を何倍か）", 4, "2x+y=7, 3x-2y=7", "右辺に数をかけ忘れる"),
    _simultaneous("chain", "A=B=C の形", 4, "2x+y=x-3y=7", "2つの式に分けられない"),
    _simultaneous("decimal", "小数を含む", 4, "0.3x+0.2y=1.6, x-y=2", "右辺に10をかけ忘れる"),
    _simultaneous("fraction", "分数を含む", 4, r"\frac{x}{2}+\frac{y}{3}=3, x-y=1", "右辺に数をかけ忘れる"),
    _simultaneous("paren", "かっこを含む", 4, "3(x-y)+2y=7, x+y=5", "整理する前に加減法を始める"),
    _simultaneous("multiply_both", "加減法（両方を何倍か）", 4, "2x+3y=12, 3x-2y=5", "そろえる係数を決められない"),
    _quadratic("square_root", "平方根の考え", 12, "3x^2=36", "解の片方（負のほう）を忘れる"),
    _quadratic("shifted_square", "平方の形", 14, "(x+3)^2=5", "かっこの中をひとまとまりと見られない"),
    _quadratic("factor", "因数分解", 12, "x^2-2x-15=0", "因数分解の後、解の符号を間違える"),
    _quadratic("completing_square", "平方の形に変形", 8, "x^2+6x+4=0", "両辺に何をたせばよいか迷う"),
    _quadratic("formula", "解の公式", 8, "2x^2-3x-1=0", "負の数を公式に代入するときに間違える"),
    _quadratic("rearrange", "整理してから解く", 6, "(x+2)(x-3)=2x-10", "右辺を0にせずに解こうとする"),
    TypeInfo(graph.LINEAR + "draw", "中2", "一次関数", "次の関数のグラフをかきなさい。", "式からグラフをかく",
             r"y=\frac{2}{3}x-1", "傾きが分数や負の数のとき、進む向きに迷う", 4, graph.draw_line),
    TypeInfo(graph.LINEAR + "read", "中2", "一次関数", "次の直線の式を求めなさい。", "グラフから式を求める",
             r"y=\frac{2}{3}x-1", "傾きの縦と横を逆にする", 4, graph.read_line),
    TypeInfo(graph.QUADRATIC + "draw", "中3", "関数 $y=ax^2$", "次の関数のグラフをかきなさい。",
             "式からグラフをかく", r"y=\frac{1}{2}x^2", "点を直線で結んでしまう", 4, graph.draw_parabola),
    TypeInfo(graph.QUADRATIC + "read", "中3", "関数 $y=ax^2$",
             "次の放物線は、関数 $y=ax^2$ のグラフです。式を求めなさい。", "グラフから式を求める",
             r"y=-\frac{1}{2}x^2", "通る点の座標を代入できない", 4, graph.read_parabola),
)}
