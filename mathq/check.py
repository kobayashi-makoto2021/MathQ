"""検算。生成に使った数ではなく、プリントに載る TeX の式そのものを読み取って確かめる。"""
import re
from fractions import Fraction
from functools import lru_cache
from math import atan2, dist, gcd, pi

from .expr import OR, Number, Roots, split_square, square_root
from .model import Problem, Step

_TOKEN = re.compile(r"\\frac|\\times|\\div|\\sqrt|\\pm|\\pi|\d+(?:\.\d+)?|[A-Za-z+\-(){}^]")
_LETTER = re.compile(r"[A-Za-z]|\\pi")
# 文字式が等しいかを見るときに、文字に入れる数
_TRIALS = [[Fraction(*n) for n in row] for row in (
    ((7, 3), (-5, 2), (11, 1), (3, 7)), ((-4, 1), (9, 5), (3, 1), (-8, 3)), ((13, 2), (2, 9), (-7, 1), (5, 1)))]


class CheckError(Exception):
    pass


@lru_cache(maxsize=1000)
def _tokens(tex: str) -> tuple[str, ...]:
    text = tex.replace(r"^\circ", "").replace(r"\angle", "").replace(" ", "")
    tokens = _TOKEN.findall(text)
    if "".join(tokens) != text:
        raise CheckError(f"読み取れない式です: {tex}")
    return tuple(tokens)


@lru_cache(maxsize=1000)
def _number(token: str) -> Fraction:
    return Fraction(token)


def evaluate(tex: str, x: Fraction | None = None, pm: int = 1, y: Fraction | None = None,
             env: dict | None = None) -> Number:
    """式の値。pm は、複号 \\pm を + と - のどちらで読むか。env を渡すと、文字の値をそこから読み、どんな根号も計算する。"""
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
        sign = signs[take()] if peek() in signs else 1
        value = sign * term()
        while peek() in signs:
            value = value + signs[take()] * term()
        return value

    def term():
        value = unit()
        while peek() in (r"\times", r"\div"):
            value = value * unit() if take() == r"\times" else value / unit()
        return value

    def unit():
        """記号を省いた積。6x\\div 2x のように、わり算でもひとまとまりになる。"""
        value = factor()
        while peek() and (peek() in ("(", r"\frac", r"\sqrt") or _LETTER.fullmatch(peek())):
            value = value * factor()
        return value

    def factor():
        value = base()
        if peek() == "^":
            take()
            base_value = value
            for _ in range(int(take()) - 1):
                value = value * base_value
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
        if env is not None and token in env:
            return env[token]
        if env is not None and token == r"\sqrt":
            return Roots.sqrt(group("{", "}"))
        if token == "x" and env is None:
            return x
        if token == "y" and env is None and y is not None:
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
        if ":" in left:  # a:b=c:d は ad=bc と同じ
            (a, b), (c, d) = left.split(":"), right.split(":")
            left, right = rf"({a})\times({d})", rf"({b})\times({c})"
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
            if any(evaluate(step.rhs, Fraction(x)) != graph.at(x) for x in (-1, 1, 2, 3)):
                raise CheckError(f"グラフと式が合いません: {step.rhs}")
        elif step.lhs:  # y=ax^2 の a を求める行。a を x と読みかえて、解を比べる
            left, right = (re.sub(r"(?<![a-z])a", "x", side) for side in (step.lhs, step.rhs))
            if not _same_solutions(Step(left, right), (graph.coefficient,)):
                raise CheckError(f"a の値と合わない行があります: {step.lhs}={step.rhs}")
    if formulas != 1:
        raise CheckError("式が1つに決まっていません")
    for x, y in points:
        if graph.at(x) != y:
            raise CheckError(f"グラフの上にない点があります: ({x},{y})")
        if not (graph.x_range[0] <= x <= graph.x_range[1] and graph.y_range[0] <= y <= graph.y_range[1]):
            raise CheckError(f"図からはみ出す点があります: ({x},{y})")


_TERM = re.compile(r"[+-]?(?:\\frac\{(\d+)\}\{(\d+)\}|(\d+(?:\.\d*[1-9])?))?"
                   r"((?:(?:\\pi|[A-Za-z])(?:\^\d)?)*)(?:\\sqrt\{(\d+)\})?")


def _terms(tex: str):
    """式を項に分けて、(係数, 文字と根号の部分) の並びにする。整理できていない項があれば None。"""
    parts = re.findall(r"[+-]?(?:\\[a-z]+|[^+\-\\])+", tex.replace(" ", ""))
    out = []
    for part in parts:
        found = _TERM.fullmatch(part)
        if not found or part in ("+", "-"):
            return None
        top, bottom, number, letters, inside = found.groups()
        if top and (gcd(int(top), int(bottom)) > 1 or bottom == "1"):
            return None
        if inside and (inside == "1" or split_square(int(inside))[0] > 1):
            return None
        if (letters or inside) and number in ("0", "1") or (number == "0" and len(parts) > 1):
            return None
        size = Fraction(int(top), int(bottom)) if top else Fraction(number or 1)
        out.append((size, letters, inside))
    return out


def _is_simplest(tex: str) -> bool:
    """同類項がまとまり、約分と根号の中の整理が済んだ式か。"""
    whole = re.fullmatch(r"-?\\frac\{(.*[A-Za-z+\-].*)\}\{(\d+)\}", tex)
    terms = _terms(whole[1] if whole else tex)
    if not terms or len({term[1:] for term in terms}) < len(terms):
        return False
    return not whole or (whole[2] != "1" and all(c.denominator == 1 for c, _, _ in terms)
                         and gcd(int(whole[2]), *(int(c) for c, _, _ in terms)) == 1)


def _is_factored(tex: str) -> bool:
    """これ以上因数分解できない式の積か。"""
    outside, factors = re.sub(r"\(.*?\)(\^2)?", "", tex), re.findall(r"\((.*?)\)", tex)
    if not factors or (outside not in ("", "-") and len(_terms(outside) or ()) != 1):
        return False
    for factor in factors:
        terms = _terms(factor)
        if not terms or len(terms) < 2 or gcd(*(int(c) for c, _, _ in terms)) > 1:
            return False
        if set.intersection(*(set(re.findall(r"[a-z]", letters)) for _, letters, _ in terms)):
            return False
        if "^2" in factor:
            c, b, a = (evaluate(factor, env={"x": Fraction(n), "y": Fraction(1)}) for n in (0, 1, -1))
            a, b = (a + b) / 2 - c, (b - a) / 2
            inside = b * b - 4 * a * c
            if inside >= 0 and split_square(int(inside) or 1)[1] == 1:
                return False
    return True


def _is_primes(tex: str) -> bool:
    """異なる素数の累乗の積が、小さい順に並んでいるか。"""
    found = [re.fullmatch(r"(\d+)(?:\^[2-9])?", part.strip()) for part in tex.split(r"\times")]
    if not all(found):
        return False
    bases = [int(m[1]) for m in found]
    return bases == sorted(set(bases)) and all(n > 1 and all(n % d for d in range(2, n)) for n in bases)


def _verify_target(problem: Problem) -> None:
    """等式の変形。ほかの文字にどんな数を入れても、どの行からも同じ値が求まることを確かめる。"""
    target = re.search(r"〔\$(.)\$〕", problem.steps[0].note)[1]
    names = sorted({t for s in problem.steps for side in s.sides for t in _tokens(side) if _LETTER.fullmatch(t)})
    for trial in _TRIALS:
        found = set()
        for step in problem.steps:
            at = [evaluate(step.lhs, env=env) - evaluate(step.rhs, env=env)
                  for n in (0, 1, 2) for env in [dict(zip(names, trial)) | {target: Fraction(n)}]]
            if at[0] == at[1] or at[2] - at[1] != at[1] - at[0]:
                raise CheckError(f"{target} の一次の式ではありません: {step.lhs}={step.rhs}")
            found.add(at[0] / (at[0] - at[1]))
        if len(found) > 1:
            raise CheckError(f"前の行と合わない行があります: {problem.key}")
    if problem.steps[-1].lhs != target or target in _tokens(problem.steps[-1].rhs):
        raise CheckError("最後の行が答えの形ではありません")


def _verify_function_text(text: str, at) -> None:
    """文章に出てくる式、点、値の組、傾き、切片が、関数と合うことを確かめる。"""
    def number(tex):
        return evaluate(tex, env={})

    for x, y in re.findall(r"\((-?\d+),(-?\d+)\)", text):
        if at(Fraction(x)) != Fraction(y):
            raise CheckError(f"グラフが通らない点です: ({x},{y})")
    for x, ys in re.findall(r"\$x=(-?\d+)\$のとき、?\$y=([^$]*)\$", text):
        if any(number(y) != at(Fraction(x)) for y in ys.split("=")):
            raise CheckError(f"関数の値と合わない説明です: {text}")
    for tex in re.findall(r"(?:関数|直線)\$y=([^$]*)\$", text):
        if any(evaluate(tex, env={"x": Fraction(n)}) != at(Fraction(n)) for n in (-1, 1, 2, 3)):
            raise CheckError(f"関数の式と合わない説明です: {text}")
    for name, value in (("傾き", lambda: at(1) - at(0)), ("切片", lambda: at(0))):
        for tex in re.findall(name + r"[はが]\$([^$]*)\$", text):
            if number(tex) != value():
                raise CheckError(f"{name}と合わない説明です: {text}")


def _verify_figure(problem: Problem) -> None:
    """図の座標から角度と長さを測り、書いてある値と比べる。"""
    env = dict(problem.env)
    scales = []
    for kind, *points, label in problem.figure.measures:
        value = float(evaluate(label, env=env))
        if kind == "angle":
            top, p, q = points
            turn = abs(atan2(p[1] - top[1], p[0] - top[0]) - atan2(q[1] - top[1], q[0] - top[0])) * 180 / pi
            if abs(min(turn, 360 - turn) - value) > 0.01:
                raise CheckError(f"図の角度と書いた値が違います: {label}")
        else:
            scales.append(dist(*points) / value)
    if scales and max(scales) > min(scales) * 1.0001:
        raise CheckError("図の長さの比が、書いた値と違います")


def _verify_words(problem: Problem) -> None:
    """文章、式、図、答えが、互いに食い違わないことを確かめる。"""
    def at(x):
        return evaluate(problem.formula, env={"x": Fraction(x)})

    if problem.formula:
        for text in (problem.head, *(step.text for step in problem.steps)):
            _verify_function_text(text, at)
    if problem.figure:
        _verify_figure(problem)
    has_pi = any(r"\pi" in step.lhs + step.rhs for step in problem.steps)
    for circle in (Fraction(3), Fraction(22, 7))[:1 + has_pi]:  # 円周率は、どんな数でも成り立つ
        env = dict(problem.env) | {r"\pi": circle}
        value = None
        for step in problem.steps:
            if step.text:
                value = None
                continue
            tex = f"{step.lhs}={step.rhs}"
            if r"\leqq" in step.lhs:
                low, high = (evaluate(side, env=env) for side in step.lhs.split(r"\leqq y\leqq "))
                ends = [Fraction(n) for n in re.search(r"\$(-?\d+)\\leqq x\\leqq (-?\d+)\$", problem.head).groups()]
                values = [at(ends[0] + (ends[1] - ends[0]) * Fraction(i, 8)) for i in range(9)]
                values += [at(0)] * (ends[0] <= 0 <= ends[1])
                if (low, high) != (min(values), max(values)):
                    raise CheckError(f"変域が違います: {step.lhs}")
            elif ":" in step.lhs:
                (a, b), (c, d) = ([evaluate(t, env=env) for t in side.split(":")] for side in (step.lhs, step.rhs))
                if a * d != b * c:
                    raise CheckError(f"成り立たない比例式です: {tex}")
            elif problem.formula and step.lhs == "y":
                if any(evaluate(step.rhs, env=env | {"x": Fraction(n)}) != at(n) for n in (-1, 1, 2, 3)):
                    raise CheckError(f"関数と合わない式です: {tex}")
            else:
                if step.lhs:
                    value = evaluate(step.lhs, env=env)
                if step.rhs and (value is None or evaluate(step.rhs, env=env) != value):
                    raise CheckError(f"成り立たない行があります: {tex}")
    last = problem.steps[-1]
    answer = last.rhs.replace(r"^\circ", "")
    if r"\leqq" not in last.lhs and last.lhs != "y" and not _is_simplest(answer):
        raise CheckError(f"最後の行が答えの形ではありません: {answer}")
    if last.lhs == "y" and last.rhs != problem.formula:
        raise CheckError("最後の行が関数の式ではありません")


def _verify_calculation(problem: Problem) -> None:
    """どの行の値も答えと等しいことと、最後の行がそれ以上計算できない数であることを確かめる。"""
    first, *rest = problem.steps
    rows = [first.lhs, *(step.rhs for step in rest)]
    names = sorted({token for tex in rows for token in _tokens(tex) if _LETTER.fullmatch(token)})
    given = dict(re.findall(r"([a-z])=(-?\d+)", problem.head))
    for trial in _TRIALS if set(names) - set(given) else _TRIALS[:1]:
        env = {name: Fraction(given[name]) if name in given else value for name, value in zip(names, trial)}
        value = evaluate(first.lhs, env=env)
        for tex in rows:
            if evaluate(tex, env=env) != value:
                raise CheckError(f"問題の式と値が違う行があります: {tex}")
        if problem.answers and value != problem.answers[0]:
            raise CheckError(f"答えと値が違います: {first.lhs}")
    is_answer = {"": _is_simplest, "factored": _is_factored, "primes": _is_primes}[problem.form]
    if not rest or not is_answer(rows[-1]) or (given and _LETTER.search(rows[-1])):
        raise CheckError(f"最後の行が答えの形ではありません: {rows[-1]}")


def verify(problem: Problem) -> None:
    """すべての行の解が、答えと一致することを確かめる。"""
    if problem.graph:
        return _verify_graph(problem)
    if problem.is_words:
        return _verify_words(problem)
    if "〔" in problem.steps[0].note:
        return _verify_target(problem)
    if problem.is_calculation:
        return _verify_calculation(problem)
    if problem.steps[-1].system:
        return _verify_system(problem)
    for step in problem.steps:
        if not _same_solutions(step, problem.answers):
            raise CheckError(f"答えと解が一致しない行があります: {step.lhs}={step.rhs}")
    last = problem.steps[-1]
    if last.lhs != "x" or "x" in last.rhs:
        raise CheckError(f"最後の行が答えの形ではありません: {last.lhs}={last.rhs}")
