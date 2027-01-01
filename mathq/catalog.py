"""作れる型の一覧。並びは、階段にするときの易しい順。"""
from collections.abc import Callable
from dataclasses import dataclass
from random import Random

from . import algebra, functions, geometry, graph, linear_eq, quadratic_eq, signed_num, simultaneous_eq, square_root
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
    group: str = ""  # 単元の中で、難易度を比べる範囲を分けるときの名前

    def public(self) -> dict:
        return {k: getattr(self, k) for k in
                ("id", "grade", "unit", "instruction", "name", "example", "helps_with", "page_limit")}


def _signed(name, group, title, page_limit, example, helps_with):
    return TypeInfo(signed_num.PREFIX + name, "中1", "正負の数", "次の計算をしなさい。",
                    title, example, helps_with, page_limit, getattr(signed_num, name), group)


def _linear(name, title, page_limit, example, helps_with):
    return TypeInfo(linear_eq.PREFIX + name, "中1", "一次方程式", "次の方程式を解きなさい。",
                    title, example, helps_with, page_limit, getattr(linear_eq, name))


def _quadratic(name, title, page_limit, example, helps_with):
    return TypeInfo(quadratic_eq.PREFIX + name, "中3", "二次方程式", "次の方程式を解きなさい。",
                    title, example, helps_with, page_limit, getattr(quadratic_eq, name))


def _simultaneous(name, title, page_limit, example, helps_with):
    return TypeInfo(simultaneous_eq.PREFIX + name, "中2", "連立方程式", "次の連立方程式を解きなさい。",
                    title, example, helps_with, page_limit, getattr(simultaneous_eq, name))


def _type(prefix, name, grade, unit, instruction, title, page_limit, example, helps_with, generate):
    """難易度は、型ごとに分けて比べる。単元の中の並びは学習する順。"""
    return TypeInfo(prefix + name, grade, unit, instruction, title, example, helps_with, page_limit, generate, name)


_CALCULATE = "次の計算をしなさい。"
_VALUE = "次の値を求めなさい。"
_EXPRESS = "次の場合について、$y$を$x$の式で表しなさい。"
_DRAW = "次の関数のグラフをかきなさい。"
_ANGLE = r"次の図で、$\angle x$の大きさを求めなさい。"
_LENGTH = "次の図で、$x$の値を求めなさい。図の数は長さ（cm）です。"


TYPES = {t.id: t for t in (
    _signed("add_subtract", "加減", "2つの数の加法・減法", 12, "(-5)-(-8)", "ひき算をたし算に直すとき、符号を変え忘れる"),
    _signed("decimal", "加減", "小数の加法・減法", 12, "(-1.2)+(+0.5)", "小数になると、絶対値の大小や位取りを間違える"),
    _signed("terms", "加減", "3つ以上の数の加法・減法", 10, "4-(-3)+(-9)-2", "かっこをはずすときに符号を間違える"),
    _signed("fraction_add", "加減", "分数の加法・減法", 6, r"(-\frac{1}{2})+(+\frac{2}{3})", "通分と符号を同時に考えられない"),
    _signed("multiply_divide", "乗除", "2つの数の乗法・除法", 16, r"(-4)\times (+7)", "積や商の符号を間違える"),
    _signed("power", "乗除", "累乗を含む乗法・除法", 10, r"-3^2\times (-2)", "(-3)^2 と -3^2 の違いがつかめていない"),
    _signed("fraction_multiply", "乗除", "分数の乗法・除法", 8, r"(-\frac{3}{4})\div (+\frac{9}{8})", "逆数にするときに符号まで変えてしまう"),
    _signed("products", "乗除", "3つの数の乗法・除法", 8, r"(-12)\div (-8)\times (-6)", "わり算を逆数のかけ算に直せない"),
    _signed("mixed", "四則", "四則の混じった計算", 10, r"7-(-3)\times 4", "計算の順序を間違える"),
    _type(algebra.PRIME, "factor", "中1", "素因数分解", "次の数を素因数分解しなさい。", "素因数分解", 6, "60",
          "どの素数でわればよいか迷う", algebra.prime_factor),
    _type(algebra.LETTERS, "add_subtract", "中1", "文字式", _CALCULATE, "一次式の加法・減法", 12, "(3x-5)-(x+2)",
          "ひくかっこの中の符号を変え忘れる", algebra.letters_add),
    _type(algebra.LETTERS, "multiply", "中1", "文字式", _CALCULATE, "一次式と数の乗法・除法", 14, "4(2x-3)",
          "後ろの項にかけ忘れる", algebra.letters_multiply),
    _type(algebra.LETTERS, "combined", "中1", "文字式", _CALCULATE, "かっこが2つある計算", 12, "3(2x-1)-2(x-4)",
          "負の数をかけるときに符号を間違える", algebra.letters_combined),
    _type(algebra.LETTERS, "value", "中1", "文字式", "次の式の値を求めなさい。", "式の値", 8, "x=-3 のとき、5-2x",
          "負の数を代入するときに、かっこを付け忘れる", algebra.letters_value),
    _linear("one_step", "移項が1回", 16, "x+3=7", "移項の意味がつかめていない"),
    _linear("two_step", "移項してわる", 12, "2x+3=11", "移項とわり算の順番に迷う"),
    _linear("both_sides", "両辺に文字がある", 12, "5x-4=2x+5", "移項で符号を間違える"),
    _linear("decimal", "小数を含む", 8, "0.2x+0.3=0.7",
            "小数を見ると手が止まる。整数の項に10をかけ忘れる"),
    _linear("paren", "かっこを含む", 10, "3(x-2)=x+4", "かっこの後ろの項にかけ忘れる"),
    _linear("fraction", "分数を含む", 6, r"\frac{2x-1}{3}=\frac{x+2}{2}",
            "分母をはらうときに、かっこを付け忘れる"),
    _type(algebra.RATIO, "solve", "中1", "比例式", "次の比例式で、$x$の値を求めなさい。", "比例式を解く", 8, "x:6=4:3",
          "かけ合わせる組を間違える", algebra.proportion),
    _type(graph.PROPORTIONAL, "formula", "中1", "比例", _EXPRESS, "比例の式を求める", 8, "x=3 のとき y=-12",
          "比例の式の形が思い出せない", functions.proportional_formula),
    _type(graph.PROPORTIONAL, "draw", "中1", "比例", _DRAW, "式からグラフをかく", 4, r"y=\frac{2}{3}x",
          "係数が分数のとき、通る点を見つけられない", graph.draw_proportional),
    _type(graph.PROPORTIONAL, "read", "中1", "比例", "次の比例のグラフの式を求めなさい。", "グラフから式を求める", 4, r"y=\frac{2}{3}x",
          "グラフが通る点を読み取れない", graph.read_proportional),
    _type(graph.INVERSE, "formula", "中1", "反比例", _EXPRESS, "反比例の式を求める", 8, "x=-2 のとき y=6",
          "比例の式と混同する", functions.inverse_from_point),
    _type(graph.INVERSE, "draw", "中1", "反比例", _DRAW, "式からグラフをかく", 4, r"y=\frac{6}{x}",
          "負の数の側の曲線をかき忘れる", graph.draw_inverse),
    _type(graph.INVERSE, "read", "中1", "反比例", "次の反比例のグラフの式を求めなさい。", "グラフから式を求める", 4, r"y=-\frac{6}{x}",
          "a の符号を間違える", graph.read_inverse),
    _type(geometry.SECTOR, "measure", "中1", "おうぎ形", _VALUE, "弧の長さと面積", 6, "半径6cm、中心角60°の弧の長さ",
          "弧の長さと面積の公式を混同する", geometry.sector_measure),
    _type(geometry.SECTOR, "angle", "中1", "おうぎ形", _VALUE, "中心角を求める", 10, "半径6cm、弧の長さ2πcm の中心角",
          "弧の長さが円周のどれだけかを考えられない", geometry.sector_angle),
    _type(geometry.SOLID, "volume", "中1", "立体", "次の立体の体積を求めなさい。", "立体の体積", 4, "半径3cm、高さ5cm の円柱",
          "錐の体積で3分の1をかけ忘れる", geometry.solid_volume),
    _type(geometry.SOLID, "surface", "中1", "立体", "次の立体の表面積を求めなさい。", "立体の表面積", 4, "半径3cm、高さ5cm の円柱",
          "側面の展開図が思い浮かばない", geometry.solid_surface),
    _type(algebra.EXPRESSIONS, "add_subtract", "中2", "式の計算", _CALCULATE, "多項式の加法・減法", 12, "(3x-2y)-(x-5y)",
          "同類項を見分けられない", algebra.expressions_add),
    _type(algebra.EXPRESSIONS, "multiply", "中2", "式の計算", _CALCULATE, "数と多項式の乗法・除法", 12, "3(2x-y)-2(x+4y)",
          "負の数をかけるときに符号を間違える", algebra.expressions_multiply),
    _type(algebra.EXPRESSIONS, "fraction", "中2", "式の計算", _CALCULATE, "分数の形の式", 6, r"\frac{2x-y}{3}-\frac{x+3y}{4}",
          "方程式のように分母をはらってしまう", algebra.expressions_fraction),
    _type(algebra.EXPRESSIONS, "monomial", "中2", "式の計算", _CALCULATE, "単項式の乗法・除法", 14, r"6x^2y\div 3x\times 2y",
          "わる式の文字を分母に入れ忘れる", algebra.expressions_monomial),
    _type(algebra.EXPRESSIONS, "value", "中2", "式の計算", "次の式の値を求めなさい。", "式の値", 6, "x=2、y=-3 のとき、2(x-3y)-(x-5y)",
          "式を簡単にする前に代入して、計算が複雑になる", algebra.expressions_value),
    _type(algebra.REARRANGE, "solve_for", "中2", "等式の変形", "次の等式を、〔　〕の中の文字について解きなさい。", "指定した文字について解く", 10,
          "3x+2y=8〔y〕", "数と同じように文字を移項できない", algebra.rearrange),
    _simultaneous("add_subtract", "加減法（そのまま）", 6, "3x+2y=16, x-2y=-8", "たすかひくかを迷う。ひくときに符号を間違える"),
    _simultaneous("substitute", "代入法", 6, "y=2x-1, 3x+2y=12", "代入するときに、かっこを付け忘れる"),
    _simultaneous("multiply_one", "加減法（片方を何倍か）", 4, "2x+y=7, 3x-2y=7", "右辺に数をかけ忘れる"),
    _simultaneous("chain", "A=B=C の形", 4, "2x+y=x-3y=7", "2つの式に分けられない"),
    _simultaneous("decimal", "小数を含む", 4, "0.3x+0.2y=1.6, x-y=2", "右辺に10をかけ忘れる"),
    _simultaneous("fraction", "分数を含む", 4, r"\frac{x}{2}+\frac{y}{3}=3, x-y=1", "右辺に数をかけ忘れる"),
    _simultaneous("paren", "かっこを含む", 4, "3(x-y)+2y=7, x+y=5", "整理する前に加減法を始める"),
    _simultaneous("multiply_both", "加減法（両方を何倍か）", 4, "2x+3y=12, 3x-2y=5", "そろえる係数を決められない"),
    _type(graph.LINEAR, "change", "中2", "一次関数", _VALUE, "変化の割合とyの増加量", 8, "y=3x-2 で、x が1から5まで増加するときの y の増加量",
          "変化の割合と増加量を混同する", functions.linear_change),
    _type(graph.LINEAR, "range", "中2", "一次関数", "次の変域を求めなさい。", "変域", 12, "y=-2x+1 で、-1≦x≦3 のときの y の変域",
          "傾きが負のとき、大小を逆に書く", functions.linear_range),
    _type(graph.LINEAR, "point", "中2", "一次関数", "次の直線の式を求めなさい。", "傾きや切片と1点から式を求める", 6, "傾きが2で、点(3,1)を通る直線",
          "b を求める式が作れない", functions.linear_point),
    _type(graph.LINEAR, "two_points", "中2", "一次関数", "次の直線の式を求めなさい。", "2点から式を求める", 4, "2点(1,2)、(3,8)を通る直線",
          "傾きの分母と分子を逆にする", functions.linear_two_points),
    _type(graph.LINEAR, "intersection", "中2", "一次関数", "次の2直線の交点の座標を求めなさい。", "2直線の交点", 6, "y=2x-1, y=-x+5",
          "交点と連立方程式の関係がつかめていない", functions.intersection),
    _type(geometry.ANGLE, "parallel", "中2", "角度", _ANGLE, "平行線と角", 6, "平行な2直線の間の折れ線の角",
          "同位角と錯角を見つけられない", geometry.angle_parallel),
    _type(geometry.ANGLE, "triangle", "中2", "角度", _ANGLE, "三角形の角", 8, "三角形の内角と外角、二等辺三角形",
          "外角の性質を使えない", geometry.angle_triangle),
    _type(geometry.ANGLE, "quadrilateral", "中2", "角度", _ANGLE, "平行四辺形の角", 6, "平行四辺形と対角線",
          "平行四辺形の性質を使えない", geometry.angle_quadrilateral),
    _type(geometry.ANGLE, "polygon", "中2", "角度", _VALUE, "多角形の角", 6, "正八角形の1つの内角",
          "内角の和の公式を忘れる", geometry.angle_polygon),
    _type(algebra.EXPAND, "monomial", "中3", "展開", _CALCULATE, "単項式と多項式の乗法・除法", 14, "2x(3x-5)",
          "後ろの項にかけ忘れる", algebra.expand_monomial),
    _type(algebra.EXPAND, "product", "中3", "展開", "次の式を展開しなさい。", "多項式どうしの乗法", 16, "(x+2)(3x-1)",
          "4つの積のどれかを忘れる", algebra.expand_product),
    _type(algebra.EXPAND, "formula", "中3", "展開", "次の式を展開しなさい。", "乗法公式", 16, "(x-3)^2",
          "平方の公式で、真ん中の項を忘れる", algebra.expand_formula),
    _type(algebra.EXPAND, "combined", "中3", "展開", _CALCULATE, "展開を組み合わせた計算", 10, "(x+2)^2-(x-1)(x+3)",
          "ひく式を展開した後、かっこを付け忘れる", algebra.expand_combined),
    _type(algebra.FACTORIZE, "common", "中3", "因数分解", "次の式を因数分解しなさい。", "共通因数", 16, "6x^2-9xy",
          "共通な因数を残してしまう", algebra.factorize_common),
    _type(algebra.FACTORIZE, "formula", "中3", "因数分解", "次の式を因数分解しなさい。", "公式の利用", 16, "x^2+5x+6",
          "和と積が合う2つの数を見つけられない", algebra.factorize_formula),
    _type(algebra.FACTORIZE, "combined", "中3", "因数分解", "次の式を因数分解しなさい。", "共通因数と公式の組み合わせ", 12, "2x^2-8x+6",
          "共通な因数をくくり出さずに終える", algebra.factorize_combined),
    _type(square_root.PREFIX, "simplify", "中3", "平方根", r"次の数を、根号の中ができるだけ小さい自然数になるように、$a\sqrt{b}$の形にしなさい。", "根号の中を簡単にする", 16, r"\sqrt{72}",
          "平方の数を見つけられない", square_root.simplify),
    _type(square_root.PREFIX, "multiply_divide", "中3", "平方根", _CALCULATE, "乗法・除法", 12, r"2\sqrt{3}\times\sqrt{6}",
          "計算の後、根号の中を簡単にし忘れる", square_root.multiply_divide),
    _type(square_root.PREFIX, "rationalize", "中3", "平方根", "次の数の分母を有理化しなさい。", "分母の有理化", 8, r"\frac{6}{\sqrt{3}}",
          "分子にかけ忘れる", square_root.rationalize),
    _type(square_root.PREFIX, "add_subtract", "中3", "平方根", _CALCULATE, "加法・減法", 16, r"\sqrt{12}+\sqrt{27}-\sqrt{3}",
          "根号の中どうしをたしてしまう", square_root.add_subtract),
    _type(square_root.PREFIX, "expand", "中3", "平方根", _CALCULATE, "展開を含む計算", 12, r"(\sqrt{3}+2)(\sqrt{3}-5)",
          "乗法公式を根号に使えない", square_root.expand),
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
    _type(graph.QUADRATIC, "formula", "中3", "関数 $y=ax^2$", _EXPRESS, "式を求める", 8, "x=3 のとき y=18",
          "x を2乗し忘れる", functions.quadratic_formula),
    _type(graph.QUADRATIC, "range", "中3", "関数 $y=ax^2$", "次の変域を求めなさい。", "変域", 10, "y=2x^2 で、-1≦x≦3 のときの y の変域",
          "x の変域に0がふくまれるとき、最小値を間違える", functions.quadratic_range),
    _type(graph.QUADRATIC, "rate", "中3", "関数 $y=ax^2$", _VALUE, "変化の割合", 6, "y=2x^2 で、x が1から3まで増加するときの変化の割合",
          "変化の割合が a と同じだと思い込む", functions.quadratic_rate),
    _type(geometry.SIMILAR, "triangle", "中3", "相似", _LENGTH, "平行線でできる相似な三角形", 4, "三角形の中の平行線",
          "対応する辺を間違える", geometry.similar_triangle),
    _type(geometry.SIMILAR, "parallel", "中3", "相似", _LENGTH, "平行線と線分の比", 6, "3本の平行線と線分",
          "比の組を間違える", geometry.similar_parallel),
    _type(geometry.SIMILAR, "area_volume", "中3", "相似", "次の$x$の値を求めなさい。", "面積の比と体積の比", 6, "相似比2:3の図形の面積",
          "相似比のまま計算してしまう", geometry.similar_ratio),
    _type(geometry.CIRCLE, "inscribed", "中3", "円周角", _ANGLE, "円周角の定理", 6, "中心角と円周角、半円の弧",
          "同じ弧に対する角を見つけられない", geometry.circle_inscribed),
    _type(geometry.PYTHAGORAS, "side", "中3", "三平方の定理", _LENGTH, "直角三角形の辺の長さ", 6, "2辺が3cm、5cm の直角三角形",
          "斜辺以外を求めるときもたしてしまう", geometry.pythagoras_side),
    _type(geometry.PYTHAGORAS, "special", "中3", "三平方の定理", _LENGTH, "特別な直角三角形", 4, "30°、60°、90°の三角形",
          "辺の比の対応を間違える", geometry.pythagoras_special),
    _type(geometry.PYTHAGORAS, "use", "中3", "三平方の定理", "次の$x$の値を求めなさい。", "いろいろな長さ", 6, "長方形の対角線",
          "直角三角形を見つけられない", geometry.pythagoras_use),
)}
