"""図形の計算（中1〜中3）。仕様は doc/14_型の仕様_図形.md。証明と作図は扱わない。

図は答えに合わせた正しい形でかくが、測って答えを出す問題ではない。
"""
from fractions import Fraction
from math import gcd, radians, tan
from random import Random

from .expr import Roots, frac, plain, split_square
from .figure import Sketch, at, between, direction, meet
from .functions import TIMES
from .model import Figure, Problem, Step

SECTOR = "geo.j1.sector."
SOLID = "geo.j1.solid."
ANGLE = "geo.j2.angle."
SIMILAR = "geo.j3.similar."
CIRCLE = "geo.j3.circle."
PYTHAGORAS = "geo.j3.pythagoras."
CM2, CM3 = r"\text{cm}^2", r"\text{cm}^3"


def _problem(type_id, steps, x=None, head="", figure: Figure | None = None) -> Problem:
    answers = (Fraction(x),) if x is not None and not isinstance(x, Roots) else ()
    return Problem(type_id, tuple(steps), answers, head=head, figure=figure, env=(("x", x),) if x is not None else ())


def _say(text, *ops) -> Step:
    return Step(text=text, ops=ops)


def _chain(unit, *rows) -> list[Step]:
    """等しい式を続けて書く。rows は (式, 説明, 操作)。単位は最後の行だけに付ける。"""
    out = [Step(rows[0][0], "", *rows[0][1:])]
    for text, *rest in rows[1:]:
        if text not in (out[-1].rhs, out[-1].lhs):
            out.append(Step("", text, *rest))
    last = out[-1]
    out[-1] = Step(last.lhs, last.rhs, last.note, last.ops, unit=unit)
    return out


def _pi(n) -> str:
    return (frac(n) if n != 1 else "") + r"\pi"


# 中1・おうぎ形

def _sector_figure(r: int, angle: int, label: bool) -> Figure:
    """中心角は図に書かれた通りの大きさでかく。"""
    s, size = Sketch(), 1.6
    o = (0.0, 0.0)
    p, q = at(o, 90 - angle / 2, size), at(o, 90 + angle / 2, size)
    s.raw(rf"\draw (0,0) -- ({p[0]:.4f},{p[1]:.4f}) arc[start angle={90 - angle / 2},delta angle={angle},radius={size}] -- cycle;")
    if angle < 180 and label:
        s.angle(o, p, q, str(angle), 0.3)
    elif label:
        s.raw(rf"\draw ({at(o, 90 - angle / 2, 0.25)[0]:.4f},{at(o, 90 - angle / 2, 0.25)[1]:.4f}) "
              rf"arc[start angle={90 - angle / 2},delta angle={angle},radius=0.25];")
        s.text((0, 0.5), rf"${angle}^\circ$")
    s.text(at(between(o, p), direction(o, p) - 90, 0.38), rf"{r}\,cm")
    return s.done()


_SECTORS = (30, 40, 45, 60, 72, 80, 90, 120, 135, 144, 150, 160, 210, 216, 225, 240, 270, 300)


def sector_measure(rng: Random) -> Problem | None:
    r, angle = rng.randint(2, 18), rng.choice(_SECTORS)
    part = Fraction(angle, 360)
    figure = _sector_figure(r, angle, True)
    rate = rf"\frac{{{angle}}}{{360}}"
    if rng.random() < 0.5:
        size = 2 * r * part
        rows = [(rf"2\pi{TIMES}{r}{TIMES}{rate}", "", ("use_formula",)),
                (rf"2\pi{TIMES}{r}{TIMES}{frac(part)}", "約分する", ("reduce",)), (_pi(size), "", ("calculate",))]
        what, rule, unit = "弧の長さ", r"（弧の長さ）＝$2\pi\times$（半径）$\times\dfrac{\text{（中心角）}}{360}$", r"\text{cm}"
    else:
        size = r * r * part
        rows = [(rf"\pi{TIMES}{r}^2{TIMES}{rate}", "", ("use_formula",)),
                (rf"\pi{TIMES}{r * r}{TIMES}{frac(part)}", "累乗の計算と約分をする", ("expand_power", "reduce")),
                (_pi(size), "", ("calculate",))]
        what, rule, unit = "面積", r"（面積）＝$\pi\times$（半径）$^2\times\dfrac{\text{（中心角）}}{360}$", CM2
    if size.denominator > 1:
        return None
    return _problem(SECTOR + "measure", [_say(rule)] + _chain(unit, *rows), None, f"おうぎ形の{what}", figure)


def sector_angle(rng: Random) -> Problem | None:
    """弧の長さか面積から中心角を求める。"""
    r, angle = rng.randint(2, 12), rng.choice(_SECTORS)
    arc, area = 2 * r * Fraction(angle, 360), r * r * Fraction(angle, 360)
    use_arc = rng.random() < 0.5
    size, whole = (arc, 2 * r) if use_arc else (area, r * r)
    if size.denominator > 1:
        return None
    what, unit = ("弧の長さ", r"\text{cm}") if use_arc else ("面積", CM2)
    rest = (rf"円周は$2\pi\times{r}={whole}\pi$なので、弧の長さは円周の$\dfrac{{{_pi(size)}}}{{{whole}\pi}}$倍" if use_arc else
            rf"円の面積は$\pi\times{r}^2={whole}\pi$なので、面積は円の$\dfrac{{{_pi(size)}}}{{{whole}\pi}}$倍")
    steps = [_say(rest, "use_formula"), _say("中心角も、$360^\\circ$の同じ倍になる。"),
             Step("x", rf"360{TIMES}\frac{{{_pi(size)}}}{{{whole}\pi}}", "", ("calculate",)),
             Step("x", str(angle), "", ("reduce", "calculate"), unit=r"{}^\circ")]
    return _problem(SECTOR + "angle", steps, angle, rf"半径が{r}\,cm、{what}が${_pi(size)}\,{unit}$のおうぎ形の中心角$x^\circ$")


# 中1・立体

def _solid_figure(kind: str, *labels: str) -> Figure:
    """立体の見取図。labels は半径（底面の辺）、高さ、母線など。"""
    s = Sketch()
    text = lambda x, y, label: s.text((x, y), rf"{label}\,cm")
    if kind == "cylinder":
        s.raw(r"\draw (0,2) ellipse[x radius=1.1,y radius=0.32]; \draw (-1.1,2) -- (-1.1,0) (1.1,2) -- (1.1,0);")
        s.raw(r"\draw (-1.1,0) arc[start angle=180,end angle=360,x radius=1.1,y radius=0.32];")
        s.raw(r"\draw[dashed] (-1.1,0) arc[start angle=180,end angle=0,x radius=1.1,y radius=0.32];")
        s.raw(r"\draw (0,2) -- (1.1,2);")
        text(0.5, 2.55, labels[0])
        text(1.65, 1, labels[1])
    elif kind == "cone":
        s.raw(r"\draw (-1.1,0) -- (0,2.2) -- (1.1,0) arc[start angle=0,end angle=-180,x radius=1.1,y radius=0.32];")
        s.raw(r"\draw[dashed] (-1.1,0) arc[start angle=180,end angle=0,x radius=1.1,y radius=0.32];")
        s.raw(r"\draw[dashed] (0,0) -- (1.1,0);")
        text(0.45, -0.55, labels[0])
        if labels[1]:
            s.raw(r"\draw[dashed] (0,0) -- (0,2.2);")
            text(-0.05, 0.85, labels[1])
        else:
            text(1.15, 1.25, labels[2])
    elif kind == "sphere":
        s.raw(r"\draw (0,0) circle[radius=1.15]; \draw (-1.15,0) arc[start angle=180,end angle=360,x radius=1.15,y radius=0.3];")
        s.raw(r"\draw[dashed] (-1.15,0) arc[start angle=180,end angle=0,x radius=1.15,y radius=0.3]; \draw (0,0) -- (1.15,0); \fill (0,0) circle[radius=1.2pt];")
        text(0.5, 0.35 + 0.15, labels[0])
    elif kind == "pyramid":
        s.raw(r"\draw (-1.3,0) -- (0.7,0) -- (1.5,0.7) -- (0.1,2.4) -- cycle (0.7,0) -- (0.1,2.4);")
        s.raw(r"\draw[dashed] (-1.3,0) -- (-0.5,0.7) -- (1.5,0.7) (-0.5,0.7) -- (0.1,2.4);")
        text(-0.3, -0.25, labels[0])
        text(1.5, 0.25, labels[0])
        if labels[1]:
            s.raw(r"\draw[dashed] (0.1,0.35) -- (0.1,2.4);")
            text(0.1, 1.05, labels[1])
        else:
            s.raw(r"\draw (-0.3,0) -- (0.1,2.4);")
            text(-0.15, 1.0, labels[2])
    else:  # 三角柱。底面は直角三角形
        s.raw(r"\draw (0,1.7) -- (1.3,2.2) -- (2.4,1.7) -- cycle (0,1.7) -- (0,0) -- (2.4,0) -- (2.4,1.7);")
        s.raw(r"\draw[dashed] (0,0) -- (1.3,0.5) -- (2.4,0) (1.3,0.5) -- (1.3,2.2);")
        s.raw(r"\draw (1.113,2.128) -- (1.28,2.05) -- (1.48,2.12);")
        text(0.4, 2.2, labels[0])
        text(2.15, 2.15, labels[1])
        text(2.85, 0.85, labels[2])
        if len(labels) > 3:
            text(1.15, 1.45, labels[3])
    return s.done()


_TRIPLES = ((3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15))


def solid_volume(rng: Random) -> Problem | None:
    kind = rng.choice(("cylinder", "cone", "sphere", "pyramid", "prism"))
    r, h = rng.randint(2, 9), rng.randint(3, 12)
    third = Fraction(1, 3)
    names = {"cylinder": "円柱", "cone": "円錐", "sphere": "球", "pyramid": "正四角錐", "prism": "三角柱"}
    if kind == "sphere":
        size = Fraction(4, 3) * r**3
        steps = [_say(r"（球の体積）＝$\dfrac{4}{3}\pi\times$（半径）$^3$")] + _chain(
            CM3, (rf"\frac{{4}}{{3}}\pi{TIMES}{r}^3", "", ("use_formula",)),
            (rf"\frac{{4}}{{3}}\pi{TIMES}{r**3}", "", ("expand_power",)), (_pi(size), "", ("calculate",)))
        figure = _solid_figure(kind, str(r))
    elif kind == "prism":
        a, b, _ = rng.choice(_TRIPLES[:2]) if rng.random() < 0.3 else (r, rng.randint(2, 9), 0)
        size = Fraction(a * b, 2)
        if size.denominator > 1:
            return None
        steps = [_say("底面積は")] + _chain(CM2, (rf"\frac{{1}}{{2}}{TIMES}{a}{TIMES}{b}", "", ("use_formula",)), (str(size), "", ("calculate",)))
        steps += [_say("（角柱の体積）＝（底面積）×（高さ）")] + _chain(CM3, (f"{size}{TIMES}{h}", "", ("use_formula",)), (str(size * h), "", ("calculate",)))
        size *= h
        figure = _solid_figure(kind, str(a), str(b), str(h))
    else:
        round_ = kind != "pyramid"
        base = r * r
        first = rf"\pi{TIMES}{r}^2" if round_ else f"{r}{TIMES}{r}"
        area = _pi(base) if round_ else str(base)
        size = base * h * (1 if kind == "cylinder" else third)
        steps = [_say("底面積は")] + _chain(CM2, (first, "", ("use_formula",)), (area, "", ("calculate",)))
        lead = "" if kind == "cylinder" else rf"\frac{{1}}{{3}}{TIMES}"
        rule = "（円柱の体積）＝（底面積）×（高さ）" if kind == "cylinder" else rf"（{names[kind][-2:]}の体積）＝$\dfrac{{1}}{{3}}\times$（底面積）×（高さ）"
        steps += [_say(rule)] + _chain(CM3, (f"{lead}{area}{TIMES}{h}", "", ("use_formula",)),
                                       (_pi(size) if round_ else str(size), "", ("calculate",) * (1 + bool(lead))))
        figure = _solid_figure(kind, str(r), str(h))
    if Fraction(size).denominator > 1:
        return None
    return _problem(SOLID + "volume", steps, None, f"{names[kind]}の体積", figure)


def solid_surface(rng: Random) -> Problem | None:
    kind = rng.choice(("cylinder", "cone", "sphere", "pyramid", "prism"))
    r, h = rng.randint(2, 9), rng.randint(3, 12)
    names = {"cylinder": "円柱", "cone": "円錐", "sphere": "球", "pyramid": "正四角錐", "prism": "三角柱"}
    if kind == "sphere":
        steps = [_say(r"（球の表面積）＝$4\pi\times$（半径）$^2$")] + _chain(
            CM2, (rf"4\pi{TIMES}{r}^2", "", ("use_formula",)), (rf"4\pi{TIMES}{r * r}", "", ("expand_power",)),
            (_pi(4 * r * r), "", ("calculate",)))
        return _problem(SOLID + "surface", steps, None, "球の表面積", _solid_figure(kind, str(r)))
    use, calc = ("use_formula",), ("calculate",)
    if kind == "prism":
        a, b, c = rng.choice(_TRIPLES)
        base, side = a * b // 2, h * (a + b + c)
        base_rows = [(rf"\frac{{1}}{{2}}{TIMES}{a}{TIMES}{b}", "", use), (str(base), "", calc)]
        side_rows = [(f"{h}{TIMES}({a}+{b}+{c})", "展開図の長方形", use), (f"{h}{TIMES}{a + b + c}", "", calc), (str(side), "", calc)]
        figure, show = _solid_figure(kind, str(a), str(b), str(h), str(c)), str
    elif kind == "cylinder":
        base, side = r * r, 2 * r * h
        base_rows = [(rf"\pi{TIMES}{r}^2", "", use), (_pi(base), "", calc)]
        side_rows = [(rf"{h}{TIMES}2\pi{TIMES}{r}", "（高さ）×（底面の円周）", use), (_pi(side), "", calc)]
        figure, show = _solid_figure(kind, str(r), str(h)), _pi
    elif kind == "cone":
        slant = h
        if slant <= r or slant > 4 * r:
            return None
        base, side = r * r, r * slant
        base_rows = [(rf"\pi{TIMES}{r}^2", "", use), (_pi(base), "", calc)]
        side_rows = [(rf"\pi{TIMES}{slant}^2{TIMES}\frac{{2\pi{TIMES}{r}}}{{2\pi{TIMES}{slant}}}", "展開図のおうぎ形", use),
                     (rf"\pi{TIMES}{slant}{TIMES}{r}", "約分する", ("reduce",)), (_pi(side), "", calc)]
        figure, show = _solid_figure(kind, str(r), "", str(slant)), _pi
    else:
        slant = h
        if slant <= r / 2 or r * slant % 2:
            return None
        base, side = r * r, 2 * r * slant
        base_rows = [(f"{r}{TIMES}{r}", "", use), (str(base), "", calc)]
        side_rows = [(rf"\frac{{1}}{{2}}{TIMES}{r}{TIMES}{slant}{TIMES}4", "三角形4つ分", use), (str(side), "", calc)]
        figure, show = _solid_figure(kind, str(r), "", str(slant)), str
    twice = kind in ("cylinder", "prism")
    steps = [_say("底面積は")] + _chain(CM2, *base_rows) + [_say("側面積は")] + _chain(CM2, *side_rows)
    steps += [_say("（表面積）＝（側面積）＋（底面積）" + ("×2" if twice else ""))]
    steps += _chain(CM2, (f"{show(side)}+{show(base)}" + (f"{TIMES}2" if twice else ""), "", ()),
                    (show(side + base * (1 + twice)), "", ("combine",) + calc * twice))
    return _problem(SOLID + "surface", steps, None, f"{names[kind]}の表面積", figure)


# 中2・角度

def _deg(*parts) -> str:
    return "".join(str(p) if isinstance(p, str) else rf"{p}^\circ" for p in parts)


def _angle_steps(x: int, *rows) -> list[Step]:
    """rows の文字列は説明、組は (式, 操作)。最後に答えを付ける。"""
    out = [_say(row) if isinstance(row, str) else Step(r"\angle x", row[0], "", row[1]) for row in rows]
    return out + [Step(r"\angle x", rf"{x}^\circ", "", ("calculate",))]


def _triangle(b: int, c: int, wide=4.0, high=2.5):
    """底角が b 度と c 度の三角形の頂点 A、B、C。枠に入る大きさにする。"""
    height = 1 / (1 / tan(radians(b)) + 1 / tan(radians(c)))  # 底辺を1としたときの高さ
    left = height / tan(radians(b))
    scale = min(wide / (max(1, left) - min(0, left)), high / height)
    return (left * scale, height * scale), (0.0, 0.0), (scale, 0.0)


def _angles(rng: Random, n: int, low=35, high=80) -> list[int]:
    return [rng.randint(low, high) for _ in range(n)]


def angle_parallel(rng: Random) -> Problem | None:
    kind = rng.choice(("bend", "bend_back", "triangle", "one"))
    a, b = _angles(rng, 2, 35, 70)
    s, top, size = Sketch(), 2.4, 4.4
    for y, name in ((top, r"\ell"), (0, "m")):
        s.line((0, y), (size, y))
        s.name((size, y), f"${name}$", 0)
    if kind in ("bend", "bend_back"):
        h = top / 2
        p = (3.4, h)
        up, down = (p[0] - h / tan(radians(a)), top), (p[0] - h / tan(radians(b)), 0.0)
        s.line(up, p, down)
        s.angle(up, (size, top), p, str(a))
        known = a + b
        if kind == "bend":
            s.angle(down, (size, 0), p, str(b))
            s.angle(p, up, down, "x", 0.3)
            x, row = known, (_deg(a, "+", b), ("find_angle",))
        else:
            s.angle(down, (size, 0), p, "x")
            s.angle(p, up, down, str(known), 0.3)
            x, row = b, (_deg(known, "-", a), ("find_angle",))
        steps = _angle_steps(x, r"折れ曲がった点を通り、$\ell$に平行な直線をひく。",
                             "平行線の錯角は等しいので、折れ曲がった角は、上と下の2つの角の和になる。", row)
    elif kind == "triangle":
        x = 180 - a - b
        apex, left, right = _triangle(a, b, 3.6, 2.4)
        scale = top / apex[1]
        if max(apex[0], right[0]) * scale > 3.8:
            return None
        apex, left, right = ((q[0] * scale + 0.3, q[1] * scale) for q in (apex, left, right))
        s.line(left, apex, right)
        s.angle(left, right, apex, str(a))
        s.angle(apex, (size, top), right, str(b))
        s.angle(apex, left, right, "x", 0.3)
        steps = _angle_steps(x, f"平行線の錯角は等しいので、三角形の右下の角は${b}^\\circ$", "三角形の内角の和は$180^\\circ$なので",
                             (_deg(180, "-(", a, "+", b, ")"), ("find_angle", "find_angle")))
    else:
        x = 180 - a
        low = (1.0 + (b - 35) / 70, 0.0)
        high = (low[0] + top / tan(radians(a)), top)
        if high[0] > 3.9:
            return None
        s.line(at(low, a + 180, 0.4), at(high, a, 0.4))
        s.angle(low, (size, 0), high, str(a))
        s.angle(high, (size, top), low, "x", 0.3)
        steps = _angle_steps(x, f"平行線の同位角は等しいので、$\\ell$の上側の角は${a}^\\circ$", "一直線の角は$180^\\circ$なので",
                             (_deg(180, "-", a), ("find_angle", "find_angle")))
    return _problem(ANGLE + "parallel", steps, x, r"$\ell\mathbin{/\!/}m$のとき", s.done())


def angle_triangle(rng: Random) -> Problem | None:
    kind = rng.choice(("inside", "outside", "from_outside", "base", "apex"))
    b, c = _angles(rng, 2)
    if kind in ("base", "apex"):
        c = b
    a = 180 - b - c
    if a < 20:
        return None
    s = Sketch()
    pa, pb, pc = _triangle(b, c)
    s.line(pa, pb, pc, close=True)
    for p, name, turn in ((pa, "A", 90), (pb, "B", 200), (pc, "C", -60)):
        s.name(p, name, turn)
    total = "三角形の内角の和は$180^\\circ$なので"
    head = ""
    if kind == "inside":
        s.angle(pb, pc, pa, str(b))
        s.angle(pc, pa, pb, str(c))
        s.angle(pa, pb, pc, "x", 0.3)
        x, rows = a, (total, (_deg(180, "-(", b, "+", c, ")"), ("find_angle",)))
    elif kind in ("outside", "from_outside"):
        far = (pc[0] + 1.1, 0.0)
        s.line(pc, far)
        s.angle(pa, pb, pc, str(a), 0.3)
        rule = "三角形の外角は、となり合わない2つの内角の和に等しいので"
        if kind == "outside":
            s.angle(pb, pc, pa, str(b))
            s.angle(pc, far, pa, "x", 0.3)
            x, rows = a + b, (rule, (_deg(a, "+", b), ("find_angle",)))
        else:
            s.angle(pb, pc, pa, "x")
            s.angle(pc, far, pa, str(a + b), 0.3)
            x, rows = b, (rule, (_deg(a + b, "-", a), ("find_angle",)))
    else:
        head = "$\\text{AB}=\\text{AC}$のとき"
        s.same(pa, pb)
        s.same(pa, pc)
        same = "二等辺三角形の底角は等しいので"
        if kind == "base":
            s.angle(pa, pb, pc, str(a), 0.3)
            s.angle(pb, pc, pa, "x")
            x, rows = b, (same, (rf"({_deg(180, '-', a)})\div2", ("find_angle", "calculate")))
        else:
            s.angle(pb, pc, pa, str(b))
            s.angle(pa, pb, pc, "x", 0.3)
            x, rows = a, (same, (_deg(180, "-", b) + rf"{TIMES}2", ("find_angle", "calculate")))
    return _problem(ANGLE + "triangle", _angle_steps(x, *rows), x, head, s.done())


def angle_quadrilateral(rng: Random) -> Problem | None:
    """平行四辺形の角。"""
    b, part = rng.randint(50, 80), rng.randint(30, 60)
    whole = 180 - b
    other = whole - part  # 角 BAC
    if not 30 <= other <= 100:
        return None
    s = Sketch()
    pa, pb, pc = _triangle(b, part, 3.2, 2.2)
    pd = (pa[0] + pc[0], pa[1])
    s.line(pa, pb, pc, pd, close=True)
    for p, name, turn in ((pa, "A", 110), (pb, "B", 220), (pc, "C", -60), (pd, "D", 30)):
        s.name(p, name, turn)
    kind = rng.choice(("diagonal", "next", "opposite"))
    if kind == "diagonal":
        s.line(pa, pc)
        s.angle(pb, pc, pa, str(b))
        s.angle(pa, pc, pd, str(part))
        s.angle(pa, pb, pc, "x", 0.3)
        x = other
        rows = (f"AD と BC は平行で、錯角は等しいので、$\\angle\\text{{ACB}}={part}^\\circ$", "三角形の内角の和は$180^\\circ$なので",
                (_deg(180, "-(", b, "+", part, ")"), ("find_angle", "find_angle")))
    elif kind == "next":
        s.angle(pb, pc, pa, str(b))
        s.angle(pc, pd, pb, "x", 0.3)
        x = whole
        rows = ("平行四辺形の、となり合う角の和は$180^\\circ$なので", (_deg(180, "-", b), ("find_angle",)))
    else:
        s.line(pa, pc)
        s.angle(pd, pa, pc, "x")
        s.angle(pa, pb, pc, str(other), 0.3)
        s.angle(pc, pa, pb, str(part))
        x = b
        rows = ("三角形の内角の和は$180^\\circ$なので、" + rf"$\angle\text{{B}}=180^\circ-({other}^\circ+{part}^\circ)={b}^\circ$",
                "平行四辺形の、向かい合う角は等しいので", (_deg(b), ("find_angle", "find_angle")))
    steps = _angle_steps(x, *rows)
    if kind == "opposite":
        steps = steps[:-1]
    return _problem(ANGLE + "quadrilateral", steps, x, "四角形 ABCD が平行四辺形のとき", s.done())


def angle_polygon(rng: Random) -> Problem | None:
    n = rng.randint(5, 20)
    kind = rng.choice(("sum", "one", "count", "outside", "figure", "figure"))
    inner = 180 * (n - 2)
    if kind == "figure":
        n = rng.choice((4, 5))
        turns = [rng.randint(360 // n - 25, 360 // n + 25) for _ in range(n - 1)]
        turns.append(360 - sum(turns))
        if not 30 <= turns[-1] <= 110 or max(turns) > 110:
            return None
        s, way, sides = Sketch(), -90, []  # 円に外から接する多角形にすると、角度を自由に決められる
        for turn in turns:
            sides.append((at((0, 0), way, 1.3), at(at((0, 0), way, 1.3), way + 90, 1)))
            way += turn
        corners = [meet(*sides[i - 1], *sides[i]) for i in range(n)]
        s.line(*corners, close=True)
        insides = [180 - turns[i - 1] for i in range(n)]
        for i, corner in enumerate(corners):
            s.angle(corner, corners[i - 1], corners[(i + 1) % n], str(insides[i]) if i else "x", 0.3)
        x, known = insides[0], insides[1:]
        steps = _angle_steps(x, rf"{'四五'[n - 4]}角形の内角の和は$180^\circ\times({n}-2)={180 * (n - 2)}^\circ$なので",
                             (_deg(180 * (n - 2), "-(", *[t for i, k in enumerate(known) for t in (("+",) if i else ()) + (k,)], ")"),
                              ("use_formula", "find_angle")))
        return _problem(ANGLE + "polygon", steps, x, "$\\angle x$の大きさ", s.done())
    degree = r"{}^\circ"
    if kind == "sum":
        return _problem(ANGLE + "polygon", [_say(r"（$n$角形の内角の和）＝$180^\circ\times(n-2)$")] + _chain(
            degree, (rf"180{TIMES}({n}-2)", "", ("use_formula",)), (rf"180{TIMES}{n - 2}", "", ()), (str(inner), "", ("calculate",))),
            None, f"{n}角形の内角の和")
    if kind == "count":
        return _problem(ANGLE + "polygon", [
            _say("$x$角形とすると"), Step(rf"180{TIMES}(x-2)", str(inner), "", ("use_formula",)),
            Step("x-2", str(n - 2), "両辺を$180$でわる", ("divide",)), Step("x", str(n), "", ("transpose",), unit=r"\text{角形}")],
            n, rf"内角の和が${inner}^\circ$の多角形は$x$角形")
    if 360 % n:
        return None
    if kind == "one":
        out = 360 // n
        return _problem(ANGLE + "polygon", [_say("多角形の外角の和は$360^\\circ$なので、1つの外角は")] + _chain(
            degree, (rf"360\div{n}", "", ("use_formula",)), (str(out), "", ("calculate",))) + [_say("（内角）＝$180^\\circ-$（外角）")]
            + _chain(degree, (f"180-{out}", "", ("find_angle",)), (str(180 - out), "", ("calculate",))), None, f"正{n}角形の1つの内角")
    return _problem(ANGLE + "polygon", [
        _say("正$x$角形とすると、外角の和は$360^\\circ$なので"), Step("x", rf"360\div{360 // n}", "", ("use_formula",)),
        Step("x", str(n), "", ("calculate",), unit=r"\text{角形}")], n, rf"1つの外角が${360 // n}^\circ$の正多角形は正$x$角形")


# 中3・相似

def _ratio_steps(rule: str, a, b, c, d, x) -> list[Step]:
    """a:b=c:d から x を求める。a〜d の1つが "x"。"""
    values = [a, b, c, d]
    place = values.index("x")
    partner = values[3 - place]
    others = [v for i, v in enumerate(values) if i not in (place, 3 - place)]
    steps = [_say(rule, "find_ratio"), Step(f"{a}:{b}", f"{c}:{d}")]
    if partner == 1:
        return steps + [Step("x", f"{others[0]}{TIMES}{others[1]}", "", ("cross_multiply",)), Step("x", plain(x), "", ("calculate",))]
    return steps + [Step(f"{partner}x", f"{others[0]}{TIMES}{others[1]}", "", ("cross_multiply",)),
                    Step(f"{partner}x", str(others[0] * others[1]), "", ("calculate",)),
                    Step("x", plain(x), f"両辺を${partner}$でわる", ("divide",))]


def similar_triangle(rng: Random) -> Problem | None:
    """平行線でできる相似な三角形。"""
    m, n = sorted(rng.sample(range(1, 7), 2))
    p, q = rng.randint(2, 6), rng.randint(2, 7)
    if gcd(m, n) > 1 or n * max(p, q) > 30 or not 0.4 <= m / n <= 0.8:
        return None
    small, big = (m * p, m * q), (n * p, n * q)  # 左の辺と底辺
    hourglass = rng.random() < 0.4
    other = big[0] * rng.uniform(0.85, 1.15)
    if not abs(big[0] - other) * 1.2 < big[1] < (big[0] + other) * 0.85:
        return None
    left = (big[0]**2 + big[1]**2 - other**2) / (2 * big[1])
    height = (big[0]**2 - left**2) ** 0.5
    scale = min(3.2 / big[1], (1.6 if hourglass else 2.6) / height)
    pb, pc, pa = (0.0, 0.0), (big[1] * scale, 0.0), (left * scale, height * scale)
    rate = m / n
    values = [small[0], big[0], small[1], big[1]]
    place = rng.randrange(4)
    x = values[place]
    shown = [str(v) for v in values]
    shown[place] = "x"
    s = Sketch()
    if hourglass:
        pd, pe = ((pa[0] + (pa[0] - p_[0]) * rate, pa[1] + (pa[1] - p_[1]) * rate) for p_ in (pb, pc))
        s.line(pb, pc, pe, pd, close=True)
        for p_, name, turn in ((pa, "O", 0), (pb, "A", 210), (pc, "B", -30), (pd, "D", 30), (pe, "C", 150)):
            s.name(p_, name, turn)
        s.length(pb, pa, shown[1], 1)
        s.length(pa, pd, shown[0], -1)
        s.length(pe, pd, shown[2], 1, 0.25)
        s.length(pb, pc, shown[3], -1, 0.25)
        head, rule = r"$\text{AB}\mathbin{/\!/}\text{CD}$のとき", "三角形 OAB と三角形 ODC は相似で、対応する辺の比は等しいので"
    else:
        pd, pe = between(pa, pb, rate), between(pa, pc, rate)
        s.line(pa, pb, pc, close=True)
        s.line(pd, pe)
        for p_, name, turn in ((pa, "A", 90), (pb, "B", 210), (pc, "C", -30), (pd, "D", 160), (pe, "E", 20)):
            s.name(p_, name, turn)
        s.length(pd, pe, shown[2], -1, 0.22)
        s.length(pb, pc, shown[3], -1, 0.25)
        # 左の辺全体の長さは、外側に寸法線で示す
        turn = direction(pb, pa) + 90
        far = at(pb, turn, 0.75), at(pa, turn, 0.75)
        s.line(*far, style="stealth-stealth,black!60")
        s.length(*far, shown[1], 1, 0.0)
        s.length(pd, pa, shown[0], 1, 0.22)
        head, rule = r"$\text{DE}\mathbin{/\!/}\text{BC}$のとき", "三角形 ADE と三角形 ABC は相似で、対応する辺の比は等しいので"
    args = [int(v) if v != "x" else v for v in shown]
    return _problem(SIMILAR + "triangle", _ratio_steps(rule, *args, x), x, head, s.done())


def similar_parallel(rng: Random) -> Problem | None:
    """3本の平行線で区切られた線分の比。"""
    m, n = rng.sample(range(1, 7), 2)
    p, q = rng.sample(range(1, 9), 2)
    values = [m * p, n * p, m * q, n * q]
    if gcd(m, n) > 1 or min(values) < 2 or max(values) > 30 or max(m, n) > 3 * min(m, n) or not 0.74 < p / q < 1.34:
        return None
    place = rng.randrange(4)
    x = values[place]
    shown = [str(v) for v in values]
    shown[place] = "x"
    slope = 0.95 * min(1, q / p)  # 左の線分の傾き（サイン）
    scale = 2.6 / ((values[0] + values[1]) * slope)
    heights = [2.6, 2.6 - values[0] * slope * scale, 0.0]
    runs = [(1 - size * size) ** 0.5 / size for size in (slope, slope * p / q)]
    start = 2.6 * runs[0] + 0.9
    wide = start + 0.9 + 2.6 * runs[1] + 0.9
    s = Sketch()
    for h, name in zip(heights, (r"\ell", "m", "n")):
        s.line((0, h), (wide, h))
        s.name((wide, h), f"${name}$", 0)
    for begin, run, pair, side in ((start, -runs[0], shown[:2], -1), (start + 0.9, runs[1], shown[2:], 1)):
        points = [(begin + run * (2.6 - h), h) for h in heights]
        s.line(points[0], points[-1])
        s.length(points[0], points[1], pair[0], side)
        s.length(points[1], points[2], pair[1], side)
    args = [int(v) if v != "x" else v for v in shown]
    return _problem(SIMILAR + "parallel", _ratio_steps("平行線で区切られた線分の比は等しいので", *args, x), x,
                    r"直線$\ell$、$m$、$n$が平行のとき", s.done())


def similar_ratio(rng: Random) -> Problem | None:
    """相似比と、面積の比、体積の比。"""
    m, n = rng.sample(range(1, 7), 2)
    k, power = rng.randint(1, 8), rng.choice((2, 2, 3))
    a, b = m**power, n**power
    given, x = a * k, b * k
    if gcd(m, n) > 1 or max(given, x) > 600 or max(a, b) > 130:
        return None
    what, unit = (("面積", CM2), ("体積", CM3))[power - 2]
    shape = "図形" if power == 2 else "立体"
    steps = [_say(f"{what}の比は、相似比の{power}乗の比になるので", "find_ratio"),
             Step(f"{given}:x", f"{m}^{power}:{n}^{power}"), Step(f"{given}:x", f"{a}:{b}", "", ("expand_power",))]
    if a == 1:
        steps += [Step("x", f"{given}{TIMES}{b}", "", ("cross_multiply",))]
    else:
        steps += [Step(f"{a}x", f"{given}{TIMES}{b}", "", ("cross_multiply",)),
                  Step("x", rf"\frac{{{given}{TIMES}{b}}}{{{a}}}", f"両辺を${a}$でわる", ("divide",))]
    steps.append(Step("x", str(x), "", ("calculate",)))
    return _problem(SIMILAR + "area_volume", steps, x,
                    rf"相似な{shape} P、Q の相似比が${m}:{n}$で、P の{what}が${given}\,{unit}$のとき、Q の{what}$x\,{unit}$")


# 中3・円周角

def circle_inscribed(rng: Random) -> Problem | None:
    kind = rng.choice(("inscribed", "center", "diameter", "crossing", "same_arc"))
    r, o = 1.5, (0.0, 0.0)
    s = Sketch()
    s.raw(rf"\draw (0,0) circle[radius={r}];")
    a = rng.randint(30, 65)
    head = "点 O は円の中心"

    def put(name, turn):
        p = at(o, turn, r)
        s.name(p, name, turn)
        return p

    if kind in ("inscribed", "center"):
        shift = rng.randint(-25, 25)
        pa, pb, pp = put("A", -90 - a), put("B", -90 + a), put("P", 90 + shift)
        s.dot(o)
        s.name(o, "O", 90 if abs(shift) > 12 else 30)
        s.line(pa, o, pb)
        s.line(pa, pp, pb)
        if kind == "inscribed":
            s.angle(o, pa, pb, str(2 * a), 0.25)
            s.angle(pp, pa, pb, "x")
            x, rows = a, ("円周角は、同じ弧の中心角の半分なので", (rf"{2 * a}^\circ\div2", ("use_theorem",)))
        else:
            s.angle(pp, pa, pb, str(a))
            s.angle(o, pa, pb, "x", 0.25)
            x, rows = 2 * a, ("中心角は、同じ弧の円周角の2倍なので", (rf"{a}^\circ{TIMES}2", ("use_theorem",)))
    elif kind == "diameter":
        pa, pb, pp = put("A", 180), put("B", 0), put("P", 2 * a)
        s.dot(o)
        s.name(o, "O", -90)
        s.line(pa, pb, pp, close=True)
        s.angle(pa, pb, pp, str(a))
        s.angle(pb, pp, pa, "x")
        x = 90 - a
        rows = ("半円の弧に対する円周角なので、$\\angle\\text{APB}=90^\\circ$", "三角形の内角の和は$180^\\circ$なので",
                (_deg(180, "-(", 90, "+", a, ")"), ("use_theorem", "find_angle")))
    else:
        b = rng.randint(25, 50)
        rest = 360 - 2 * a - 2 * b
        gap = rest * rng.uniform(0.4, 0.6)
        if min(gap, rest - gap) < 50:
            return None
        start = -90 - b  # 弧 BC が下、弧 DA が上
        pb, pc = put("B", start), put("C", start + 2 * b)
        pd = put("D", start + 2 * b + gap)
        pa = put("A", start + 2 * b + gap + 2 * a)
        head = "4点 A、B、C、D は同じ円の周上にある"
        cross = meet(pa, pc, pb, pd)
        s.line(pa, pc)
        s.line(pb, pd)
        s.line(pa, pb)
        s.line(pc, pd)
        if kind == "crossing":  # 角 BAC = b、角 ABD = a
            s.angle(pd, pb, pc, str(b))
            s.angle(pb, pa, pd, str(a))
            s.angle(cross, pb, pc, "x", 0.25)
            x = a + b
            rows = (f"弧 BC に対する円周角は等しいので、$\\angle\\text{{BAC}}={b}^\\circ$", "三角形の外角は、となり合わない2つの内角の和なので",
                    (_deg(b, "+", a), ("use_theorem", "find_angle")))
        else:
            s.angle(pd, pb, pc, str(b))
            s.angle(pa, pb, pc, "x")
            x, rows = b, ("弧 BC に対する円周角は等しいので",)
            steps = [_say(rows[0], "use_theorem"), Step(r"\angle x", rf"{b}^\circ")]
            s.angle(pc, pa, pd, str(a))
            return _problem(CIRCLE + "inscribed", steps, x, head, s.done())
    return _problem(CIRCLE + "inscribed", _angle_steps(x, *rows), x, head, s.done())


# 中3・三平方の定理

def _root(n: int) -> str:
    s, d = split_square(n)
    return str(s) if d == 1 else ("" if s == 1 else str(s)) + rf"\sqrt{{{d}}}"


def _take_root(n: int) -> list[Step]:
    """x^2=n から答えまで。x は長さなので正の数。"""
    s, d = split_square(n)
    steps = [Step("x", rf"\sqrt{{{n}}}", "$x>0$なので", ("take_root",))]
    if s > 1:
        steps.append(Step("x", _root(n), "", ("simplify_root",) if d > 1 else ()))
    return steps


def _right_triangle(a: float, b: float):
    """直角をはさむ辺が a（横）と b（縦）の直角三角形。"""
    scale = min(3.4 / a, 2.3 / b)
    return (a * scale, 0.0), (0.0, 0.0), (a * scale, b * scale)


def pythagoras_side(rng: Random) -> Problem | None:
    a, b = rng.randint(2, 12), rng.randint(2, 12)
    if not 0.4 <= a / b <= 2.5:
        return None
    s = Sketch()
    corner, left, top = _right_triangle(a, b)
    s.line(left, corner, top, close=True)
    s.right(corner, left, top)
    if rng.random() < 0.5:
        n = a * a + b * b
        s.length(left, corner, str(a), -1)
        s.length(corner, top, str(b), -1)
        s.length(left, top, "x", 1)
        steps = [Step("x^2", f"{a}^2+{b}^2", "", ("use_theorem",)), Step("x^2", f"{a * a}+{b * b}", "", ("expand_power",) * 2),
                 Step("x^2", str(n), "", ("calculate",))]
    else:
        c = rng.randint(max(a, 3), 15)
        n = c * c - a * a
        if n <= 0 or not 0.4 <= a / n**0.5 <= 2.5:
            return None
        s = Sketch()
        corner, left, top = _right_triangle(a, n**0.5)
        s.line(left, corner, top, close=True)
        s.right(corner, left, top)
        s.length(left, corner, str(a), -1)
        s.length(corner, top, "x", -1)
        s.length(left, top, str(c), 1)
        steps = [Step(f"{a}^2+x^2", f"{c}^2", "", ("use_theorem",)), Step("x^2", f"{c * c}-{a * a}", "", ("expand_power", "expand_power", "transpose")),
                 Step("x^2", str(n), "", ("calculate",))]
    if split_square(n)[1] > 50:
        return None
    return _problem(PYTHAGORAS + "side", [_say("三平方の定理から")] + steps + _take_root(n), Roots.sqrt(n), "", s.done())


def pythagoras_special(rng: Random) -> Problem | None:
    """30°・60°・90°と45°・45°・90°の三角形。"""
    k, half = rng.randint(2, 12), rng.random() < 0.5
    s = Sketch()
    if half:
        corner, left, top = _right_triangle(1, 1)
        sides, angle, rule = (1, 1, 2), 45, r"3つの辺の比は$1:1:\sqrt{2}$なので"
    else:
        corner, left, top = _right_triangle(3**0.5, 1)
        sides, angle, rule = (3, 1, 4), 30, r"3つの辺の比は$1:2:\sqrt{3}$なので"
    s.line(left, corner, top, close=True)
    s.right(corner, left, top)
    s.angle(left, corner, top, str(angle), 0.55)
    given, want = rng.sample(range(3), 2)
    p, q = sides[want], sides[given]  # 2乗した比
    x = k * Roots.sqrt(Fraction(p, q))
    shown = {given: str(k), want: "x"}
    ends = ((left, corner, -1), (corner, top, -1), (left, top, 1))
    for i, label in shown.items():
        s.length(ends[i][0], ends[i][1], label, ends[i][2])
    if p == q:
        steps = [_say(rule, "use_theorem"), Step("x", str(k))]
        return _problem(PYTHAGORAS + "special", steps, x, "", s.done())
    a, b = _root(p), _root(q)
    steps = [_say(rule, "use_theorem"), Step(f"x:{k}", f"{a}:{b}", "", ("find_ratio",))]
    times = f"{k}{TIMES}{a}" if a != "1" else str(k)
    steps.append(Step(f"{b}x" if b != "1" else "x", times, "", ("cross_multiply",)))
    product = str(k) if a == "1" else _root(k * k * p)
    if split_square(q)[1] > 1:  # 分母を有理化する
        top = k * (split_square(p)[0] if split_square(p)[1] == 1 else 0)
        if not top:
            return None
        g = gcd(top, q)
        steps += [Step("x", rf"\frac{{{top}}}{{{b}}}", "", ("divide",)),
                  Step("x", rf"\frac{{{top}{b}}}{{{q}}}", "分母を有理化する", ("rationalize",))]
        if g > 1:
            up = f"{top // g if top != g else ''}{b}"
            steps.append(Step("x", up if g == q else rf"\frac{{{up}}}{{{q // g}}}", "約分する", ("reduce",)))
    else:
        divisor = split_square(q)[0]
        if product != times:
            steps.append(Step(f"{b}x" if b != "1" else "x", product, "", ()))
        if divisor > 1:
            size, inside = split_square(k * k * p)
            tail = "" if inside == 1 else rf"\sqrt{{{inside}}}"
            g = gcd(size, divisor)
            up = f"{size // g}{tail}" if size != g or not tail else tail
            steps.append(Step("x", up if g == divisor else rf"\frac{{{up}}}{{{divisor}}}", f"両辺を${divisor}$でわる", ("divide",)))
    return _problem(PYTHAGORAS + "special", steps, x, "", s.done())


def pythagoras_use(rng: Random) -> Problem | None:
    """平面図形や立体、座標への利用。"""
    kind = rng.choice(("rectangle", "equilateral", "isosceles", "box", "points"))
    square = ("expand_power",)
    theorem = ("use_theorem",)
    if kind == "rectangle":
        a, b = rng.randint(2, 12), rng.randint(2, 12)
        n, head = a * a + b * b, rf"縦{a}\,cm、横{b}\,cm の長方形の対角線の長さ$x$\,cm"
        steps = [_say("対角線で分けた直角三角形で、三平方の定理から"), Step("x^2", f"{a}^2+{b}^2", "", theorem),
                 Step("x^2", f"{a * a}+{b * b}", "", square * 2)]
    elif kind == "box":
        a, b, c = (rng.randint(2, 9) for _ in range(3))
        n, head = a * a + b * b + c * c, rf"縦{a}\,cm、横{b}\,cm、高さ{c}\,cm の直方体の対角線の長さ$x$\,cm"
        steps = [_say(rf"底面の対角線の2乗は、三平方の定理から${a}^2+{b}^2$", "use_theorem"),
                 _say("底面の対角線と高さで、もう一度三平方の定理を使うと"),
                 Step("x^2", f"{a}^2+{b}^2+{c}^2", "", theorem), Step("x^2", f"{a * a}+{b * b}+{c * c}", "", square * 3)]
    elif kind == "points":
        p, q = ((rng.randint(-6, 6), rng.randint(-6, 6)) for _ in range(2))
        a, b = abs(p[0] - q[0]), abs(p[1] - q[1])
        if not a or not b:
            return None
        n, head = a * a + b * b, f"2点$({p[0]},{p[1]})$、$({q[0]},{q[1]})$の間の距離$x$"
        steps = [_say(f"$x$座標の差は${a}$、$y$座標の差は${b}$", "calculate", "calculate"), _say("三平方の定理から"),
                 Step("x^2", f"{a}^2+{b}^2", "", theorem), Step("x^2", f"{a * a}+{b * b}", "", square * 2)]
    else:
        half = rng.randint(1, 8)
        side = 2 * half if kind == "equilateral" else rng.randint(half + 1, 15)
        if kind == "isosceles" and side == 2 * half:
            return None
        n = side * side - half * half
        head = (rf"1辺が{side}\,cm の正三角形の高さ$x$\,cm" if kind == "equilateral" else
                rf"等しい2辺が{side}\,cm、底辺が{2 * half}\,cm の二等辺三角形の高さ$x$\,cm")
        steps = [_say(rf"高さは底辺を2等分するので、底辺の半分は{half}\,cm", "calculate"), _say("三平方の定理から"),
                 Step(f"{half}^2+x^2", f"{side}^2", "", theorem),
                 Step("x^2", f"{side * side}-{half * half}", "", square * 2 + ("transpose",))]
    if split_square(n)[1] > 100:
        return None
    return _problem(PYTHAGORAS + "use", steps + [Step("x^2", str(n), "", ("calculate",))] + _take_root(n), Roots.sqrt(n), head)
