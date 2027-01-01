"""難易度の計算。規則は doc/06_難易度.md、点数は points.toml。"""
import re
import tomllib
from pathlib import Path

from .expr import Surd
from .model import Problem

POINTS = tomllib.loads(Path(__file__).with_name("points.toml").read_text(encoding="utf-8"))
VERSION: str = POINTS["version"]

_MULTIPLY = {"scale_decimal", "clear_fraction"}


def _largest_integer(problem: Problem) -> int:
    """途中式に出てくる整数の最大。両辺にかける数は数えない。"""
    found = [0]
    for step in problem.steps:
        if _MULTIPLY.isdisjoint(step.ops):
            text = re.sub(r"\d+\.\d+", " ", " ".join((*step.sides, step.text)))
            found += [int(n) for n in re.findall(r"\d+", text)]
    return max(found)


def rating(problem: Problem) -> int:
    """計算の負担。プリントに表示するレーティング。"""
    operation, number = POINTS["operation"], POINTS["number"]
    total = 0
    for step in problem.steps:
        for op in step.ops:
            total += number[op] if op in number else operation[op]
    largest = _largest_integer(problem)
    if largest >= 100:
        total += number["three_digits"]
    elif largest >= 10:
        total += number["two_digits"]
    parts = [n for x in problem.answers for n in ((x.a, x.b) if isinstance(x, Surd) else (x,))]
    if problem.is_calculation or problem.is_words:
        has_fraction = r"\frac" in "".join(problem.steps[-1].sides)
    else:
        has_fraction = any(n.denominator != 1 for n in parts)
    if has_fraction:
        total += number["fraction_answer"]
    return total


def appearance(problem: Problem) -> int:
    """見た目の難しさ。問題の式だけから決める。"""
    points = POINTS["appearance"]
    first = problem.steps[0]
    text = problem.head if problem.is_words else " ".join(first.sides)
    return sum(value for name, value in points.items() if {
        "fraction": r"\frac" in text,
        "decimal": bool(re.search(r"\d\.\d", text)),
        "fine_decimal": bool(re.search(r"\d\.\d\d", text)),
        "paren": "(" in text,
        "both_sides": "x" in first.lhs and "x" in first.rhs,
    }[name])
