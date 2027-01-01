"""図形をかく道具。座標の単位は cm。角度と長さは、書いた値を measures に残し、検算で座標と比べる。"""
from math import atan2, cos, degrees, radians, sin

from .model import Figure


def at(center, angle: float, radius: float):
    """center から angle 度の向きに radius 進んだ点。"""
    return center[0] + radius * cos(radians(angle)), center[1] + radius * sin(radians(angle))


def direction(p, q) -> float:
    return degrees(atan2(q[1] - p[1], q[0] - p[0]))


def between(p, q, rate: float = 0.5):
    return p[0] + (q[0] - p[0]) * rate, p[1] + (q[1] - p[1]) * rate


def meet(p, q, r, s):
    """直線 pq と直線 rs の交点。"""
    a, b = q[0] - p[0], q[1] - p[1]
    c, d = s[0] - r[0], s[1] - r[1]
    t = ((r[0] - p[0]) * d - (r[1] - p[1]) * c) / (a * d - b * c)
    return p[0] + a * t, p[1] + b * t


def _xy(p) -> str:
    return f"({p[0]:.4f},{p[1]:.4f})"


class Sketch:
    def __init__(self):
        self.lines = []
        self.measures = []

    def line(self, *points, style="", close=False):
        path = " -- ".join(map(_xy, points)) + (" -- cycle" if close else "")
        self.lines.append(rf"\draw[{style}] {path};")

    def raw(self, tikz: str):
        self.lines.append(tikz)

    def text(self, p, label: str):
        self.lines.append(rf"\node[inner sep=1pt,fill=white,fill opacity=0.85,text opacity=1] at {_xy(p)} {{\footnotesize {label}}};")

    def name(self, p, label: str, angle: float):
        """点の名前。点から見て angle 度の側に置く。"""
        self.lines.append(rf"\node[inner sep=0pt] at {_xy(at(p, angle, 0.28))} {{\footnotesize {label}}};")

    def dot(self, p):
        self.lines.append(rf"\fill {_xy(p)} circle[radius=1.2pt];")

    def angle(self, top, p, q, label: str, radius=0.4):
        """角 p-top-q に弧と大きさをかく。"""
        start, turn = direction(top, p), (direction(top, q) - direction(top, p)) % 360
        if turn > 180:
            start, turn = start + turn, 360 - turn
        self.lines.append(rf"\draw {_xy(at(top, start, radius))} arc[start angle={start:.4f},delta angle={turn:.4f},radius={radius}];")
        far = radius + (0.34 if turn > 75 else 0.42 if turn > 50 else 0.52)
        self.text(at(top, start + turn / 2, far), "$x$" if label == "x" else rf"${label}^\circ$")
        self.measures.append(("angle", top, p, q, label))

    def right(self, top, p, q, size=0.22):
        """直角の印。"""
        a, b = direction(top, p), direction(top, q)
        corner = at(at(top, a, size), b, size)
        self.line(at(top, a, size), corner, at(top, b, size))
        self.measures.append(("angle", top, p, q, "90"))

    def length(self, p, q, label: str, side: float = 1, gap=0.3):
        """辺 pq の長さ。side が 1 なら p から q を見て左側、-1 なら右側に書く。"""
        self.text(at(between(p, q), direction(p, q) + 90 * side, gap), f"${label}$")
        self.measures.append(("length", p, q, label))

    def same(self, p, q):
        """長さが等しい印。"""
        middle, turn = between(p, q), direction(p, q) + 90
        self.line(at(middle, turn, 0.1), at(middle, turn, -0.1))

    def done(self) -> Figure:
        return Figure(tuple(self.lines), tuple(self.measures))
