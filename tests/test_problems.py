import re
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
              "decimal": (8, 14), "fraction": (9, 15), "paren": (9, 15), "multiply_both": (12, 14)}.items()},
          **{"signed_num_" + name: value for name, value in {
              "add_subtract": (2, 4), "decimal": (3, 4), "terms": (3, 7), "fraction_add": (7, 9),
              "multiply_divide": (2, 3), "power": (2, 6), "fraction_multiply": (3, 7), "products": (3, 8),
              "mixed": (2, 7)}.items()}}


NEW_RANGES = {
    "calc.j1.prime_factor.factor": (3, 7),
    "calc.j1.letters.add_subtract": (5, 6),
    "calc.j1.letters.multiply": (4, 5),
    "calc.j1.letters.combined": (7, 8),
    "calc.j1.letters.value": (3, 6),
    "calc.j1.proportion_eq.solve": (3, 8),
    "calc.j1.proportional.formula": (4, 7),
    "calc.j1.proportional.draw": (3, 5),
    "calc.j1.proportional.read": (4, 7),
    "calc.j1.inverse.formula": (5, 6),
    "calc.j1.inverse.draw": (5, 6),
    "calc.j1.inverse.read": (5, 6),
    "geo.j1.sector.measure": (6, 7),
    "geo.j1.sector.angle": (7, 7),
    "geo.j1.solid.volume": (5, 9),
    "geo.j1.solid.surface": (5, 11),
    "calc.j2.expressions.add_subtract": (5, 6),
    "calc.j2.expressions.multiply": (4, 8),
    "calc.j2.expressions.fraction": (10, 14),
    "calc.j2.expressions.monomial": (2, 5),
    "calc.j2.expressions.value": (10, 14),
    "calc.j2.rearrange.solve_for": (1, 4),
    "calc.j2.linear_func.change": (4, 8),
    "calc.j2.linear_func.range": (4, 5),
    "calc.j2.linear_func.point": (4, 8),
    "calc.j2.linear_func.two_points": (8, 13),
    "calc.j2.linear_func.intersection": (8, 12),
    "geo.j2.angle.parallel": (3, 5),
    "geo.j2.angle.triangle": (4, 5),
    "geo.j2.angle.quadrilateral": (4, 5),
    "geo.j2.angle.polygon": (5, 7),
    "calc.j3.expand.monomial": (4, 7),
    "calc.j3.expand.product": (4, 5),
    "calc.j3.expand.formula": (3, 5),
    "calc.j3.expand.combined": (8, 9),
    "calc.j3.factorize.common": (4, 5),
    "calc.j3.factorize.formula": (5, 6),
    "calc.j3.factorize.combined": (7, 9),
    "calc.j3.square_root.simplify": (4, 6),
    "calc.j3.square_root.multiply_divide": (1, 5),
    "calc.j3.square_root.rationalize": (4, 7),
    "calc.j3.square_root.add_subtract": (3, 10),
    "calc.j3.square_root.expand": (4, 7),
    "calc.j3.quadratic_func.formula": (3, 7),
    "calc.j3.quadratic_func.range": (4, 8),
    "calc.j3.quadratic_func.rate": (8, 11),
    "geo.j3.similar.triangle": (5, 7),
    "geo.j3.similar.parallel": (6, 7),
    "geo.j3.similar.area_volume": (5, 8),
    "geo.j3.circle.inscribed": (3, 6),
    "geo.j3.pythagoras.side": (7, 11),
    "geo.j3.pythagoras.special": (2, 11),
    "geo.j3.pythagoras.use": (7, 13),
}


def _name(type_id):
    if type_id in NEW_RANGES:
        return type_id.removeprefix("calc.").replace(".", "_")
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
            if type_id not in NEW_RANGES:
                self.assertLessEqual(max(abs(float(x)) for x in problem.answers or (0,)), 100 if "signed" in type_id else 17)
            key = "" if problem.is_words else problem.key.removeprefix(problem.head)
            self.assertNotRegex(key.removesuffix("=0"), r"(?<![\d.])1x|\+-|--|(?<![\d.])0(?!\.)")
            seen.add(rating(problem))
        self.assertEqual((min(seen), max(seen)), NEW_RANGES.get(type_id) or RANGES[_name(type_id)])


for _id in TYPES:
    setattr(Generators, "test_" + _name(_id), lambda self, type_id=_id: self.check(type_id))


class Check(unittest.TestCase):
    def test_evaluate(self):
        self.assertEqual(evaluate(r"\frac{2x-1}{3}\times 6", Fraction(8)), 30)
        self.assertEqual(evaluate("-2(x+3)-0.5x", Fraction(2)), -11)
        for bad in ("2+", "y", "(x", r"\input{a}"):
            with self.assertRaises(CheckError):
                evaluate(bad, Fraction(1))

    def test_evaluate_signed_numbers(self):
        for tex, value in (("-3^2", -9), ("(-3)^2", 9), ("-2^3", -8), (r"(-12)\div (-8)\times (-6)", -9),
                           (r"7-(-3)\times 4", 19), (r"+(\frac{2}{3}-\frac{1}{2})", Fraction(1, 6)),
                           ("(-1.2)+(+0.5)", Fraction(-7, 10))):
            self.assertEqual(evaluate(tex, Fraction(0)), value)

    def test_calculation(self):
        def problem(*rows):
            return Problem("t", (Step(r"(-6)\div (+4)"), *(Step("", row) for row in rows)), (Fraction(-3, 2),))

        verify(problem(r"-\frac{6}{4}", r"-\frac{3}{2}"))
        verify(problem("-1.5"))
        # 途中の誤り、答えの誤り、約分していない、計算が残っている、答えの行がない
        for rows in ((r"\frac{6}{4}", r"-\frac{3}{2}"), (r"\frac{3}{2}",), (r"-\frac{6}{4}",), (r"-(6\div 4)",), ()):
            with self.subTest(rows), self.assertRaises(CheckError):
                verify(problem(*rows))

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
        for type_id in (t for t in TYPES if t.endswith((".draw", ".read"))):
            rng = Random(3)
            while (problem := TYPES[type_id].generate(rng)) is None:
                pass
            verify(problem)
            graph = problem.graph
            a, b, c = graph.curve
            if graph.inverse:
                broken = [replace(problem, graph=replace(graph, inverse=graph.inverse + 1))]
            else:
                broken = [replace(problem, graph=replace(graph, curve=curve)) for curve in ((a + 1, b, c), (a, b + 1, c), (a, b, c + 1))]
            broken.append(replace(problem, graph=replace(graph, points=((1, 11),))))
            broken.append(replace(problem, steps=problem.steps + (Step(text="点$(1,11)$を通る。"),)))
            for item in broken:
                with self.subTest(type_id), self.assertRaises(CheckError):
                    verify(item)


class CheckNewUnits(unittest.TestCase):
    """新しい単元の検算が、わざと入れた間違いを見つけるか。"""

    def bad(self, problem):
        with self.assertRaises(CheckError):
            verify(problem)

    def make(self, type_id):
        rng = Random(3)
        while (problem := TYPES[type_id].generate(rng)) is None:
            pass
        verify(problem)
        return problem

    def chain(self, first, *rows, **options):
        return Problem("t", (Step(first), *(Step("", row) for row in rows)), (), **options)

    def test_letters(self):
        verify(self.chain("2(x+y)-3x", "2x+2y-3x", "-x+2y"))
        verify(self.chain(r"6x^2y\div 3x", r"\frac{6x^2y}{3x}", "2xy"))
        for rows in (("2x+y-3x", "-x+2y"), ("-x+y",), ("2x-3x+2y",), ("2(x+y)-3x",)):
            self.bad(self.chain("2(x+y)-3x", *rows))
        self.bad(self.chain(r"\frac{2x+4y}{6}", r"\frac{2x+4y}{6}"))
        self.bad(self.chain("2x-5", r"2\times 3-5", "1", head="$x=-3$のとき、"))

    def test_factors(self):
        verify(self.chain("2x^2-8", "2(x^2-4)", "2(x+2)(x-2)", form="factored"))
        for answer in ("2(x^2-4)", "(2x+4)(x-2)", "2(x+2)(x+2)", "2x^2-8"):
            self.bad(self.chain("2x^2-8", answer, form="factored"))
        verify(self.chain("60", r"2^2\times 3\times 5", form="primes"))
        for answer in (r"4\times 15", r"2\times 2\times 3\times 5", r"2^2\times 3\times 7"):
            self.bad(self.chain("60", answer, form="primes"))

    def test_roots(self):
        verify(self.chain(r"\sqrt{2}\times\sqrt{6}+\sqrt{3}", r"3\sqrt{3}"))
        for answer in (r"2\sqrt{3}", r"\sqrt{27}", r"2\sqrt{3}+\sqrt{3}"):
            self.bad(self.chain(r"\sqrt{2}\times\sqrt{6}+\sqrt{3}", answer))

    def test_rearranged_equation(self):
        first = Step("3x+2y", "8", "〔$y$〕")
        verify(Problem("t", (first, Step("2y", "-3x+8"), Step("y", r"\frac{-3x+8}{2}")), ()))
        for last in (Step("y", r"\frac{3x+8}{2}"), Step("2y", "-3x+8"), Step("x", r"\frac{-2y+8}{3}")):
            self.bad(Problem("t", (first, last), ()))

    def test_words(self):
        """文章の数、途中の行、答えのどれかを変えると見つける。"""
        for type_id in ("calc.j1.proportional.formula", "calc.j2.linear_func.two_points", "calc.j3.quadratic_func.formula"):
            problem = self.make(type_id)
            self.bad(replace(problem, formula=problem.formula + "+1"))
            self.bad(replace(problem, steps=problem.steps[:-1] + (Step("y", "7x+7"),)))
            self.bad(replace(problem, env=tuple((name, value + 1) for name, value in problem.env)))
        for type_id in ("calc.j2.linear_func.range", "calc.j3.quadratic_func.range"):
            self.bad(replace(self.make(type_id), steps=(Step(r"-99\leqq y\leqq 99"),)))
        self.bad(replace(self.make("calc.j3.quadratic_func.formula"), head="$x=3$のとき$y=1000$"))

    def test_figures(self):
        """図に書いた角度や長さ、答えが、かいた図と違えば見つける。"""
        for type_id in (t for t in TYPES if t.startswith(("geo.j2", "geo.j3"))):
            problem = self.make(type_id)
            self.bad(replace(problem, steps=problem.steps[:-1] + (Step(problem.steps[-1].lhs, "999"),)))
            if not problem.figure:
                continue
            x = dict(problem.env)["x"]
            self.bad(replace(problem, env=(("x", x + 1),)))
            *points, label = problem.figure.measures[0]
            if label != "x" and len(problem.figure.measures) > 1:
                wrong = ((*points, str(int(label) + 1)),) + problem.figure.measures[1:]
                self.bad(replace(problem, figure=replace(problem.figure, measures=wrong)))

    def test_solids(self):
        """体積と表面積を、問題の文章と図の数だけから、公式で計算し直す。"""
        for type_id in ("geo.j1.solid.volume", "geo.j1.solid.surface"):
            rng, kinds = Random(4), set()
            for _ in range(500):
                problem = TYPES[type_id].generate(rng)
                if problem is None:
                    continue
                kinds.add(problem.head)
                n = [int(v) for line in problem.figure.tikz for v in re.findall(r"(\d+)\\,cm", line)]
                r, h = n[0], n[-1]
                if "三角柱" in problem.head:
                    a, b, h = n[:3]
                    value = Fraction(a * b * h, 2) if "体積" in problem.head else a * b + h * (a + b + n[-1])
                elif "体積" in problem.head:
                    value = {"円柱": r * r * h, "円錐": Fraction(r * r * h, 3), "球の": Fraction(4 * r**3, 3),
                             "正四": Fraction(r * r * h, 3)}[problem.head[:2]]
                else:
                    value = {"円柱": 2 * r * h + 2 * r * r, "円錐": r * h + r * r, "球の": 4 * r * r,
                             "正四": r * r + 2 * r * h}[problem.head[:2]]
                self.assertEqual(evaluate(problem.steps[-1].rhs, env={r"\pi": Fraction(1)}), value, problem.head)
            self.assertEqual(len(kinds), 5)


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
