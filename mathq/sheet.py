"""依頼を確かめ、条件に合う問題を選んで並べる。"""
import re
from collections import Counter
from dataclasses import asdict, dataclass
from random import Random, SystemRandom

from .catalog import TYPES
from .check import verify
from .difficulty import VERSION, appearance, rating
from .model import Problem

MAX_COUNT = 20
# 階段の種類ごとの、同じ段に置く問題数
ORDERS = {"fixed": None, "gentle_steps": 3, "standard_steps": 2, "steep_steps": 1}
SHOW_RATING = ("none", "answers", "both")
AVOID = ("negative",)
_POOL = 60
_TRIES = 20000
_REPEATS = 500


class RequestError(Exception):
    """依頼の内容が原因で作れないとき。"""


@dataclass(frozen=True)
class Request:
    types: tuple[str, ...]
    count: int
    seed: int
    order: str = "standard_steps"
    show_rating: str = "none"
    rating_min: int | None = None
    rating_max: int | None = None
    answer_max: int | None = None
    avoid: tuple[str, ...] = ()


@dataclass(frozen=True)
class Item:
    problem: Problem
    rating: int
    appearance: int


@dataclass(frozen=True)
class Sheet:
    request: Request
    items: tuple[Item, ...]
    points_version: str = VERSION


def default_count(types: tuple[str, ...]) -> int:
    """省略時の問題数。10問までで A4 1枚に収まる偶数。ただし、どの型も2問は入れる。"""
    space = sum(1 / TYPES[t].page_limit for t in types) / len(types)
    return max(min(10, int(1 / space) // 2 * 2), 2 * len(types))


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def parse_request(data) -> Request:
    if not isinstance(data, dict):
        raise RequestError("依頼は JSON のオブジェクトで送ってください。")
    unknown = sorted(set(data) - set(Request.__dataclass_fields__))
    if unknown:
        raise RequestError(f"知らない項目です: {', '.join(unknown)}")
    data = {k: v for k, v in data.items() if v is not None}

    types = data.get("types")
    if not isinstance(types, list) or not types or not all(isinstance(t, str) for t in types):
        raise RequestError("types に、型の ID を1つ以上並べてください。")
    missing = [t for t in types if t not in TYPES]
    if missing:
        raise RequestError(f"知らない型です: {', '.join(missing)}")
    data["types"] = tuple(t for t in TYPES if t in types)  # 易しい順にそろえる

    limits = {"count": (1, MAX_COUNT), "seed": (0, 2**31 - 1), "rating_min": (0, 1000),
              "rating_max": (0, 1000), "answer_max": (1, 1000)}
    for name, (low, high) in limits.items():
        if name in data and not (_is_int(data[name]) and low <= data[name] <= high):
            raise RequestError(f"{name} は {low}〜{high} の整数にしてください。")
    for name, choices in (("order", tuple(ORDERS)), ("show_rating", SHOW_RATING)):
        if name in data and data[name] not in choices:
            raise RequestError(f"{name} は {' / '.join(choices)} から選んでください。")
    avoid = data.get("avoid", [])
    if not isinstance(avoid, list) or any(a not in AVOID for a in avoid):
        raise RequestError(f"avoid は {' / '.join(AVOID)} を並べてください。")
    data["avoid"] = tuple(sorted(set(avoid)))
    data.setdefault("count", default_count(data["types"]))
    data.setdefault("seed", SystemRandom().randrange(1, 1_000_000))
    request = Request(**data)
    if None not in (request.rating_min, request.rating_max) and request.rating_min > request.rating_max:
        raise RequestError("rating_min が rating_max より大きくなっています。")
    return request


def _has_negative(problem: Problem) -> bool:
    """問題の式に引き算や負の数があるか、途中式に負の数が現れるか。"""
    if problem.graph:  # グラフの問題では、式の係数だけを見る
        return problem.graph.coefficient < 0 or min(problem.graph.curve) < 0
    first = problem.steps[0]
    return "-" in problem.head + "".join(first.sides) or any(
        re.search(r"(^|,|=)-|\\pm", side) for step in problem.steps for side in step.sides)


def _pool(type_id: str, request: Request, rng: Random, size: int) -> list[Item]:
    """条件に合う、重複のない問題を size 問まで集める。"""
    found: dict[str, Item] = {}
    rejected = Counter()
    repeated = 0
    for _ in range(_TRIES):
        problem = TYPES[type_id].generate(rng)
        if problem is None:
            continue
        if problem.key in found:
            repeated += 1
            if repeated == _REPEATS:  # 種類の少ない型では、もう新しい問題が出ない
                break
            continue
        value = rating(problem)
        reasons = [name for name, bad in (
            ("rating_min", request.rating_min is not None and value < request.rating_min),
            ("rating_max", request.rating_max is not None and value > request.rating_max),
            ("answer_max", request.answer_max is not None and max((abs(float(x)) for x in problem.answers), default=0) > request.answer_max),
            ("avoid: negative", "negative" in request.avoid and _has_negative(problem)),
        ) if bad]
        if reasons:
            rejected.update(reasons)
            continue
        repeated = 0
        found[problem.key] = Item(problem, value, appearance(problem))
        if len(found) == size:
            break
    if not found:
        causes = "、".join(name for name, _ in rejected.most_common())
        raise RequestError(f"{type_id} では、条件に合う問題が見つかりませんでした。原因の条件: {causes}")
    return list(found.values())


def _levels(count: int, types: tuple[str, ...], per_level: int) -> list[tuple[str, int]]:
    """段ごとの (型, 問題数)。最初の型から最後の型まで、均等に割り当てる。"""
    number = -(-count // per_level)
    if number < len(types):
        raise RequestError(f"型が {len(types)} 個ありますが、段は {number} 段しかありません。"
                           "問題数を増やすか、型を減らすか、order を急な階段にしてください。")
    sizes = [per_level] * (number - 1) + [count - per_level * (number - 1)]
    return [(types[i * len(types) // number], size) for i, size in enumerate(sizes)]


def _group(type_id: str) -> tuple[str, str, str]:
    return TYPES[type_id].unit, TYPES[type_id].instruction, TYPES[type_id].group


def _variety(problem: Problem):
    """似た問題が続かないように見るもの。方程式では答え、グラフでは傾きなどの係数。"""
    if problem.graph:
        return problem.graph.inverse, *problem.graph.curve[:2]
    return problem.answers or problem.steps[-1].sides


def make_sheet(request: Request) -> Sheet:
    rng = Random(request.seed)
    per_level = ORDERS[request.order]
    if per_level is None:
        if request.count < len(request.types):
            raise RequestError("問題数が型の数より少ないため、すべての型を入れられません。")
        size, rest = divmod(request.count, len(request.types))
        levels = [(t, size + (i < rest)) for i, t in enumerate(request.types)]
    else:
        levels = _levels(request.count, request.types, per_level)

    chosen: list[Item] = []
    answers = Counter()
    for type_id in request.types:
        sizes = [size for t, size in levels if t == type_id]
        pool = _pool(type_id, request, rng, _POOL)
        used = {item.problem.key for item in chosen}  # 別の型の問題が答えを教えてしまわないように
        pool = [item for item in pool if item.problem.key not in used]
        # 前の段より易しくならないようにする。単元や指示が違う問題の値は比べられない
        if per_level and chosen and _group(chosen[-1].problem.type_id) == _group(type_id):
            pool = [item for item in pool if item.rating >= chosen[-1].rating]
        if len(pool) < sum(sizes):
            raise RequestError(f"{type_id} では、条件に合う問題が {sum(sizes)} 問必要ですが、"
                               f"{len(pool)} 問しか見つかりませんでした。条件をゆるめるか、問題数を減らしてください。")
        ratings = sorted(item.rating for item in pool)
        picked: list[Item] = []
        for i, size in enumerate(sizes):
            target = ratings[(2 * i + 1) * len(ratings) // (2 * len(sizes))]
            for _ in range(size):
                # 目標の難易度に近く、同じ答えが続かないものを選ぶ
                distance = (lambda item: abs(item.rating - target)) if per_level else (lambda item: 0)
                best = min(pool, key=lambda item: (distance(item), answers[_variety(item.problem)]))
                pool.remove(best)
                answers[_variety(best.problem)] += 1
                picked.append(best)
        chosen += sorted(picked, key=lambda item: item.rating) if per_level else picked
    for item in chosen:
        verify(item.problem)
    return Sheet(request, tuple(chosen))


def describe(sheet: Sheet) -> dict:
    """返答に載せる、実際に使った条件と各問の情報。"""
    return {
        "conditions": asdict(sheet.request),
        "points_version": sheet.points_version,
        "problems": [{"number": i, "type": item.problem.type_id, "rating": item.rating,
                      "appearance": item.appearance}
                     for i, item in enumerate(sheet.items, 1)],
    }
