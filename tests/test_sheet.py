import unittest

from mathq.catalog import TYPES
from mathq.sheet import ORDERS, RequestError, make_sheet, parse_request
from mathq.tex import _title, render

P = "calc.j1.linear_eq."
LADDER = [P + n for n in ("one_step", "two_step", "both_sides", "paren", "fraction")]


def make(**data):
    return make_sheet(parse_request(data))


class Sheets(unittest.TestCase):
    def test_ladder(self):
        for seed in range(30):
            items = make(types=LADDER, seed=seed).items
            self.assertEqual([i.problem.type_id for i in items], [t for t in LADDER for _ in range(2)])
            ratings = [i.rating for i in items]
            self.assertEqual(ratings, sorted(ratings))
            self.assertEqual(len({i.problem.key for i in items}), 10)

    def test_same_seed_same_sheet(self):
        self.assertEqual(make(types=LADDER, seed=5), make(types=LADDER, seed=5))
        self.assertNotEqual(make(types=LADDER, seed=5).items, make(types=LADDER, seed=6).items)

    def test_default_count_fits_one_page(self):
        self.assertEqual(parse_request({"types": LADDER}).count, 10)
        for name, count in (("one_step", 10), ("decimal", 8), ("fraction", 6)):
            self.assertEqual(parse_request({"types": [P + name]}).count, count)

    def test_default_count_covers_every_type(self):
        """型をいくつ選んでも、問題数を省略した依頼は作れる。"""
        for unit in {t.split(".")[2] for t in TYPES}:
            ids = [t for t in TYPES if t.split(".")[2] == unit]
            for n in range(1, len(ids) + 1):
                sheet = make(types=ids[-n:], seed=2)
                self.assertEqual({i.problem.type_id for i in sheet.items}, set(ids[-n:]))

    def test_signed_numbers(self):
        """学習順に並び、難易度は加減・乗除・四則それぞれの中で上がる。途中式は問題用で見えない。"""
        ids = [t for t in TYPES if ".signed_num." in t]
        for seed in range(30):
            items = make(types=ids, seed=seed, count=18).items
            self.assertEqual([i.problem.type_id for i in items], [t for t in ids for _ in range(2)])
            for group in ("加減", "乗除", "四則"):
                ratings = [i.rating for i in items if TYPES[i.problem.type_id].group == group]
                self.assertEqual(ratings, sorted(ratings))
        sheet = make(types=ids, seed=1, count=18)
        shown = [line for line in render(sheet, False).splitlines() if line.startswith("& ") and r"\phantom" not in line]
        self.assertEqual(len(shown), 18)

    def test_graph_sheet_hides_answers(self):
        """かく問題のグラフと、読む問題の式は、問題用の TeX で見えない。"""
        curve = "line width=1pt"
        for unit in ("linear", "quadratic"):
            grade = "j2" if unit == "linear" else "j3"
            draw, read = (f"calc.{grade}.{unit}_func.{name}" for name in ("draw", "read"))
            sheet = make(types=[draw, read], seed=1, order="steep_steps")
            self.assertEqual(render(sheet, False).count(curve), 2)
            self.assertEqual(render(sheet, True).count(curve), 4)
            self.assertEqual(render(sheet, False).count(r"\phantom"), 4)
            self.assertNotIn(r"\fill (", render(sheet, False))
            self.assertEqual(len({i.problem.key for i in sheet.items}), 4)

    def test_new_units_hide_answers(self):
        """問題用では、途中式と答えがすべて phantom の中にある。"""
        for type_id in TYPES:
            sheet = make(types=[type_id], seed=2, count=2)
            shown, answers = render(sheet, False), render(sheet, True)
            self.assertNotEqual(shown, answers)
            self.assertGreaterEqual(shown.count(r"\phantom"), 2)
            self.assertNotIn(r"\phantom", answers)
            for item in sheet.items:
                if item.problem.is_words:
                    body = render(sheet, False)
                    self.assertEqual(body.count(r"\phantom{\begin{minipage}"), 2)

    def test_title_leaves_room_for_name(self):
        def title(*units):
            return _title([t for t in TYPES.values() if t.unit in units])

        self.assertEqual(title("相似", "円周角", "三平方の定理"), "中3 相似・円周角・三平方の定理")
        self.assertEqual(title("一次方程式", "連立方程式"), "中1 一次方程式・中2 連立方程式")
        self.assertEqual(title("展開", "因数分解", "平方根", "二次方程式"), "中3 まとめ")
        self.assertEqual(title("正負の数", "一次関数", "三平方の定理"), "中1〜中3 まとめ")

    def test_mixed_units(self):
        self.assertEqual(len(make(types=[P + "fraction", "calc.j3.quadratic_eq.square_root"], seed=1, count=8).items), 8)

    def test_conditions(self):
        items = make(types=[P + "decimal"], seed=1, rating_max=6, answer_max=5, avoid=["negative"]).items
        for item in items:
            self.assertLessEqual(item.rating, 6)
            self.assertLessEqual(abs(item.problem.answers[0]), 5)
            self.assertNotIn("-", item.problem.key)

    def test_impossible_condition_names_cause(self):
        with self.assertRaisesRegex(RequestError, "rating_max"):
            make(types=[P + "fraction"], rating_max=3)

    def test_bad_requests(self):
        for data in ([], {}, {"types": []}, {"types": ["x"]}, {"types": [[]]}, {"types": LADDER, "tex": "a"},
                     {"types": LADDER, "count": 21}, {"types": LADDER, "count": True},
                     {"types": LADDER, "order": []}, {"types": LADDER, "avoid": [{}]},
                     {"types": LADDER, "seed": "1"}, {"types": LADDER, "rating_min": 5, "rating_max": 2}):
            with self.subTest(data), self.assertRaises(RequestError):
                parse_request(data)

    def test_problem_sheet_only_hides(self):
        """問題用の途中式はすべて phantom の中にあり、ほかは解答用と同じ。"""
        sheet = make(types=LADDER, seed=1)
        body = render(sheet, False)
        shown = [line for line in body.splitlines() if "&" in line and r"\phantom" not in line]
        self.assertEqual(len(shown), 10)
        self.assertNotIn("解答", body)
        self.assertNotIn(r"\phantom", render(sheet, True))


def _every_count(order):
    def test(self):
        for count in (1, 7, 10, 20):
            for type_id in (t for t in TYPES if not t.endswith((".draw", ".read"))):  # 放物線は種類が少ない
                self.assertEqual(len(make(types=[type_id], order=order, count=count, seed=3).items), count)
    return test


for _order in ORDERS:
    setattr(Sheets, f"test_every_count_{_order}", _every_count(_order))
