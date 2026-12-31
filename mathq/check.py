"""検算。生成に使った数ではなく、プリントに載る TeX の式そのものを読み取って確かめる。"""
import re
from fractions import Fraction
from functools import lru_cache

from .expr import OR, Number, square_root
from .model import Problem, Step

_TOKEN = re.compile(r"\\frac|\\times|\\sqrt|\\pm|\d+(?:\.\d+)?|[xy+\-(){}^]")


class CheckError(Exception):
    pass


@lru_cache(maxsize=1000)
def _tokens(tex: str) -> tuple[str, ...]:
    text = tex.replace(" ", "")
    tokens = _TOKEN.findall(text)
    if "".join(tokens) != text:
        raise CheckError(f"読み取れない式です: {tex}")
    return tuple(tokens)


@lru_cache(maxsize=1000)
def _number(token: str) -> Fraction:
    return Fraction(token)


def evaluate(tex: str, x: Fraction, pm: int = 1, y: Fraction | None = None) -> Number:
    """式の値。pm は、複号 \\pm を + と - のどちらで読むか。"""
    tokens = _tokens(tex)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take(expected=None):
        nonlocal pos
        token = peek()
        if token is None or (expected and token != expected):
            raise CheckError(f"式の形が正しくありません: {tex}")
        pos += 1
        return token

    signs = {"+": 1, "-": -1, r"\pm": pm}

    def expr():
        sign = signs[take()] if peek() in ("-", r"\pm") else 1
        value = sign * term()
        while peek() in signs:
            value = value + signs[take()] * term()
        return value

    def term():
        value = factor()
        while True:
            if peek() == r"\times":
                take()
                value = value * factor()
            elif peek() in ("x", "y", "(", r"\frac", r"\sqrt"):
                value = value * factor()
            else:
                return value

    def factor():
        value = base()
        if peek() == "^":
            take()
            take("2")
            value = value * value
        return value

    def group(opening, closing):
        take(opening)
        value = expr()
        take(closing)
        return value

    def base():
        if peek() == "(":
            return group("(", ")")
        token = take()
        if token == "x":
            return x
        if token == "y" and y is not None:
            return y
        if token == r"\frac":
            return group("{", "}") / group("{", "}")
        if token == r"\sqrt":
            return square_root(group("{", "}"))
        if token[0].isdigit():
            return _number(token)
        raise CheckError(f"式の形が正しくありません: {tex}")

    value = expr()
    if pos != len(tokens):
        raise CheckError(f"式の形が正しくありません: {tex}")
    return value


def _equations(step: Step):
    """1行を、「または」、複号、解の並びで分けた方程式にする。"""
    for part in f"{step.lhs}={step.rhs}".split(OR):
        left, right = part.split("=")
        for value in right.split(","):
            for pm in (1, -1) if r"\pm" in value else (1,):
                yield left, value, pm


def _coefficients(left: str, right: str, pm: int):
    """左辺-右辺 を ax^2+bx+c と見たときの a, b, c。"""
    at = {n: evaluate(left, Fraction(n), pm) - evaluate(right, Fraction(n), pm) for n in (0, 1, -1, 2)}
    c = at[0]
    a, b = (at[1] + at[-1]) / 2 - c, (at[1] - at[-1]) / 2
    if at[2] != 4 * a + 2 * b + c:
        raise CheckError(f"二次以下の式ではありません: {left}={right}")
    return a, b, c


def _same_solutions(step: Step, answers: tuple) -> bool:
    """この行の解が、答えと過不足なく一致するか。"""
    found = [_coefficients(*equation) for equation in _equations(step)]
    if any(a for a, _, _ in found):
        if len(found) != 1 or len(answers) > 2:
            return False
        a, b, c = found[0]
        first, last = answers[0], answers[-1]  # 重解なら同じ数
        return b == -a * (first + last) and c == a * (first * last)
    return all(b for _, b, _ in found) and {-c / b for _, b, c in found} == set(answers)


@lru_cache(maxsize=50000)
def _plane(left: str, right: str):
    """左辺-右辺 を ax+by+c と見たときの a, b, c。"""
    at = {(x, y): evaluate(left, Fraction(x), y=Fraction(y)) - evaluate(right, Fraction(x), y=Fraction(y))
          for x, y in ((0, 0), (1, 0), (0, 1), (1, 1))}
    c = at[0, 0]
    a, b = at[1, 0] - c, at[0, 1] - c
    if at[1, 1] != a + b + c:
        raise CheckError(f"一次の式ではありません: {left}={right}")
    return a, b, c


def _verify_system(problem: Problem) -> None:
    """どの行も答えで成り立つことと、連立した式の解が1組に決まることを確かめる。"""
    x, y = problem.answers
    for i, step in enumerate(problem.steps):
        if step.system:
            planes = [_plane(*pair) for pair in step.system]
        else:  # A=B=C は、A=B と B=C に分けて見る
            sides = f"{step.lhs}={step.rhs}".split("=")
            planes = [_plane(*pair) for pair in zip(sides, sides[1:])]
        if any(a * x + b * y + c != 0 or (a == 0 and b == 0) for a, b, c in planes):
            raise CheckError(f"答えと合わない行があります: {'='.join(step.sides)}")
        if step.system or i == 0:
            (a, b, _), (c, d, _) = planes
            if a * d == b * c:
                raise CheckError(f"解が1組に決まりません: {'='.join(step.sides)}")
    if problem.steps[-1].system != (("x", str(x)), ("y", str(y))):
        raise CheckError("最後の行が答えの形ではありません")


def _verify_graph(problem: Problem) -> None:
    """図のグラフ、印をつける点、文章の座標、式が、すべて同じ関数を表すことを確かめる。"""
    graph = problem.graph
    points = list(graph.points)
    formulas = 0
    for step in problem.steps:
        points += step.table
        points += [(int(x), int(y)) for x, y in re.findall(r"\((-?\d+),(-?\d+)\)", step.text)]
        for right, way, up in re.findall(r"右へ\$(\d+)\$、(上|下)へ\$(\d+)\$", step.text):
            if Fraction(int(up) if way == "上" else -int(up), int(right)) != graph.curve[1]:
                raise CheckError(f"傾きと合わない説明です: {step.text}")
        for name, value in (("傾き", graph.curve[1]), ("切片", graph.curve[2])):
            for tex in re.findall(name + r"[はが]\$(.*?)\$", step.text):
                if evaluate(tex, Fraction(0)) != value:
                    raise CheckError(f"{name}と合わない説明です: {step.text}")
        if step.lhs == "y":
            formulas += 1
            if any(evaluate(step.rhs, Fraction(x)) != graph.at(x) for x in (-1, 0, 1, 2)):
                raise CheckError(f"グラフと式が合いません: {step.rhs}")
        elif step.lhs:  # y=ax^2 の a を求める行。a を x と読みかえて、解を比べる
            left, right = (re.sub(r"(?<![a-z])a", "x", side) for side in (step.lhs, step.rhs))
            if not _same_solutions(Step(left, right), (graph.curve[0],)):
                raise CheckError(f"a の値と合わない行があります: {step.lhs}={step.rhs}")
    if formulas != 1:
        raise CheckError("式が1つに決まっていません")
    for x, y in points:
        if graph.at(x) != y:
            raise CheckError(f"グラフの上にない点があります: ({x},{y})")
        if not (graph.x_range[0] <= x <= graph.x_range[1] and graph.y_range[0] <= y <= graph.y_range[1]):
            raise CheckError(f"図からはみ出す点があります: ({x},{y})")


def verify(problem: Problem) -> None:
    """すべての行の解が、答えと一致することを確かめる。"""
    if problem.graph:
        return _verify_graph(problem)
    if problem.steps[-1].system:
        return _verify_system(problem)
    for step in problem.steps:
        if not _same_solutions(step, problem.answers):
            raise CheckError(f"答えと解が一致しない行があります: {step.lhs}={step.rhs}")
    last = problem.steps[-1]
    if last.lhs != "x" or "x" in last.rhs:
        raise CheckError(f"最後の行が答えの形ではありません: {last.lhs}={last.rhs}")
