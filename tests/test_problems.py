import unittest
from dataclasses import replace
from fractions import Fraction
from random import Random

from mathq.catalog import TYPES
from mathq.check import CheckError, evaluate, verify
from mathq.difficulty import appearance, rating
from mathq.expr import OR, Surd
from mathq.linear_eq import _line, _problem, _solve
from mathq.model import Problem, Step

RANGES = {"one_step": (2, 3), "two_step": (3, 4), "both_sides": (4, 6),
          "paren": (6, 8), "decimal": (4, 8), "fraction": (9, 13),
          "square_root": (1, 6), "shifted_square": (2, 5), "factor": (4, 7),
          "completing_square": (7, 10), "formula": (9, 13), "rearrange": (10, 14),
          "linear_func_draw": (4, 6), "linear_func_read": (5, 7),
          "quadratic_func_draw": (4, 6), "quadratic_func_read": (4, 7),
          **{"simultaneous_eq_" + name: value for name, value in {
              "add_subtract": (6, 9), "substitute": (9, 12), "multiply_one": (8, 12), "chain": (8, 13),
              "decimal": (8, 14), "fraction": (9, 15), "paren": (9, 15), "multiply_both": (12, 14)}.items()}}


def _name(type_id):
    unit, name = type_id.split(".")[2:]
    return name if unit in ("linear_eq", "quadratic_eq") else f"{unit}_{name}"


class Generators(unittest.TestCase):
    """20000回ずつ作り、出てきたすべての問題を検算する。型ごとに test_型の名前 がある。"""

    def check(self, type_id):
        rng, seen, keys = Random(1), set(), set()
        for _ in range(20000):
            problem = TYPES[type_id].generate(rng)
            if problem is None or problem.key in keys:
                continue
            keys.add(problem.key)
            verify(problem)
            self.assertEqual(problem.type_id, type_id)
            self.assertLessEqual(max(abs(float(x)) for x in problem.answers or (0,)), 17)
            self.assertNotRegex(problem.key.removesuffix("=0"), r"(?<![\d.])1x|\+-|--|(?<![\d.])0(?!\.)")
            seen.add(rating(problem))
        self.assertEqual((min(seen), max(seen)), RANGES[_name(type_id)])


for _id in TYPES:
    setattr(Generators, "test_" + _name(_id), lambda self, type_id=_id: self.check(type_id))


class Check(unittest.TestCase):
    def test_evaluate(self):
        self.assertEqual(evaluate(r"\frac{2x-1}{3}\times 6", Fraction(8)), 30)
        self.assertEqual(evaluate("-2(x+3)-0.5x", Fraction(2)), -11)
        for bad in ("2+", "y", "(x", r"\input{a}"):
            with self.assertRaises(CheckError):
                evaluate(bad, Fraction(1))

    def test_detects_mistakes(self):
        for steps, x in (((Step("x+3", "7"), Step("x", "5")), 4),
                         ((Step("x", "x"), Step("x", "4")), 4),
                         ((Step("x+3", "7"),), 4)):
            with self.assertRaises(CheckError):
                verify(Problem("t", steps, (Fraction(x),)))

    def test_quadratic(self):
        r = (Surd.make(-3, -1, 5), Surd.make(-3, 1, 5))
        good = (Step("x^2+6x+4", "0"), Step("(x+3)^2", "5"), Step("x+3", r"\pm\sqrt{5}"), Step("x", r"-3\pm\sqrt{5}"))
        verify(Problem("t", good, r))
        two = (Fraction(-3), Fraction(5))
        verify(Problem("t", (Step("x+3", f"0{OR}x-5=0"), Step("x", "-3,5")), two))
        for step in (Step("x+3", r"\sqrt{5}"), Step("(x+3)^2", "4"), Step("x", r"3\pm\sqrt{5}")):
            with self.assertRaises(CheckError):
                verify(Problem("t", good[:1] + (step,) + good[-1:], r))
        for step in (Step("x+3", "0"), Step("x+3", f"0{OR}x+5=0")):  # 解の片方がない、符号の間違い
            with self.assertRaises(CheckError):
                verify(Problem("t", (step, Step("x", "-3,5")), two))

    def test_simultaneous(self):
        answer = (Fraction(3), Fraction(1))
        end = Step(system=(("x", "3"), ("y", "1")))
        first = Step(system=(("4x+y", "13"), ("4x+3y", "15")))
        verify(Problem("t", (first, Step("(4x+3y)-(4x+y)", "15-13"), Step("2y", "2"), end), answer))
        verify(Problem("t", (Step("x+y", "2x-2y=4"), end), answer))
        same = Step(system=(("x+y", "4"), ("2x+2y", "8")))  # 解が1組に決まらない
        for steps in ((first, Step("2y", "4"), end), (first, Step("(4x+3y)-(4x+y)", "15+13"), end), (same, end),
                      (Step("x+y", "2x-2y=5"), end), (first, Step(system=(("x", "1"), ("y", "3"))))):
            with self.assertRaises(CheckError):
                verify(Problem("t", steps, answer))

    def test_graph(self):
        """式、図、点、説明のどれか1つが違えば見つける。"""
        for type_id in (t for t in TYPES if "_func." in t):
            rng = Random(3)
            while (problem := TYPES[type_id].generate(rng)) is None:
                pass
            verify(problem)
            graph = problem.graph
            a, b, c = graph.curve
            broken = [replace(problem, graph=replace(graph, curve=curve)) for curve in ((a + 1, b, c), (a, b + 1, c), (a, b, c + 1))]
            broken.append(replace(problem, graph=replace(graph, points=((1, 11),))))
            broken.append(replace(problem, steps=problem.steps + (Step(text="点$(1,11)$を通る。"),)))
            for item in broken:
                with self.subTest(type_id), self.assertRaises(CheckError):
                    verify(item)


class Difficulty(unittest.TestCase):
    """doc/06_難易度.md の計算例。"""

    def check(self, problem, look, load):
        verify(problem)
        self.assertEqual((appearance(problem), rating(problem)), (look, load))

    def test_examples(self):
        for a, b, c, d, x, look, load in ((1, 3, 0, 7, 4, 0, 2), (2, 3, 0, 11, 4, 0, 4), (5, -4, 2, 5, 3, 1, 5)):
            self.check(_problem("t", _solve(a, b, c, d, _line(a, b, c, d)), x), look, load)
        self.check(_problem("t", [Step("3(x-2)", "x+4")] + _solve(
            3, -6, 1, 4, _line(3, -6, 1, 4, ops=("expand",))), 5), 2, 8)
        self.check(_problem("t", [Step(r"\frac{2x-1}{3}", r"\frac{x+2}{2}", ops=("clear_fraction",))] + _solve(
            4, -2, 3, 6, _line(4, -2, 3, 6, ops=("expand",) * 2)), 8), 4, 11)
        self.check(_problem("t", [Step("0.2x+0.3", "0.7", ops=("scale_decimal",))] + _solve(
            2, 3, 0, 7, _line(2, 3, 0, 7)), 2), 2, 5)
        self.check(_problem("t", [Step("0.37x-1.4", "0.08x+2.95", ops=("scale_decimal",))] + _solve(
            37, -140, 8, 295, _line(37, -140, 8, 295)), 15), 4, 11)
