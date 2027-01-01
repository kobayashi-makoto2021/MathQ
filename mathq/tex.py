r"""問題用と解答用の TeX を書き出す。render が作るのは本文（body.tex）だけで、前置きは PREAMBLE。

2つの違いは、途中式を \phantom で消すかどうかだけ。大きさは残るので、配置がそろう。
"""
import re
from itertools import groupby

from .catalog import TYPES
from .expr import OR
from .model import Graph
from .sheet import Item, Sheet

# すべてのプリントに共通の準備。フォントを一通り使ってから標準入力を待ち、合図が来たら body.tex を組む。
# 準備には10秒ほどかかるので、build.py が依頼の前に済ませておく。
PREAMBLE = r"""\documentclass[paper=a4paper,fontsize=11pt]{jlreq}
\usepackage[haranoaji]{luatexja-preset}
\usepackage{amsmath,amssymb}
\usepackage[top=14mm,bottom=20mm,left=15mm,right=15mm,footskip=10mm]{geometry}
\usepackage{fancyhdr}
\usepackage{tikz}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\setlength{\parindent}{0pt}
\newcommand{\blank}[1]{\underline{\hspace{#1}}}
\begin{document}
\setbox0=\vbox{\hsize=80mm
  {\large\bfseries 中1 あ}\par あ1{\small あ1$x^2$}{\footnotesize あ1$x^2$}{\scriptsize あ1$x$}\par
  $\begin{aligned}[t]\dfrac{x^2}{\sqrt{3}} & =\boldsymbol{\dfrac{x^2\pm\sqrt{3}}{2}}\text{ または \footnotesize $x^2$を}\end{aligned}$\par
  $\begin{cases}x=1 & \cdots\text{①}\end{cases}$
  \begin{tikzpicture}\draw[-stealth] (0,0) grid[step=1] (1,1) node {\scriptsize O};\end{tikzpicture}}
\setbox0=\hbox{}
\directlua{if not io.read() then os.exit(1) end}
\input{body.tex}
\end{document}
"""

_NOTICE = "ここにあるのは解き方の一例です。ほかの方法でも、正しく計算して同じ答えになっていれば正解です。"


def _figure(graph: Graph, answers: bool) -> str:
    """5mm 方眼の座標軸とグラフ。問題用では、かくべきグラフと点を書き出さない。"""
    (left, right), (bottom, top) = graph.x_range, graph.y_range
    out = [r"\begin{tikzpicture}[x=5mm,y=5mm]",
           rf"\useasboundingbox ({left - 0.6},{bottom - 0.6}) rectangle ({right + 0.9},{top + 0.8});",
           rf"\draw[black!35,line width=0.3pt] ({left},{bottom}) grid[step=1] ({right},{top});",
           rf"\draw[-stealth] ({left - 0.4},0) -- ({right + 0.6},0) node[below,inner sep=2pt] {{\small $x$}};",
           rf"\draw[-stealth] (0,{bottom - 0.4}) -- (0,{top + 0.6}) node[left,inner sep=2pt] {{\small $y$}};",
           rf"\node[{"above" if top < 5 else "below"} left,inner sep=1.5pt] at (0,0) {{\scriptsize O}};"]
    label = r"\node[{0},inner sep=1.5pt,fill=white,fill opacity=0.8,text opacity=1] at ({1}) {{\scriptsize ${2}$}};"
    out += [label.format("below=1pt", f"{n},0", n) for n in range(left, right + 1) if n and n % 5 == 0]
    out += [label.format("left=1pt", f"0,{n}", n) for n in range(bottom, top + 1) if n and n % 5 == 0]
    if answers or graph.shown:
        a, b, c = map(float, graph.curve)
        edge = top if a >= 0 else bottom
        x = min(right, (edge / a) ** 0.5) if a else right
        y = float(graph.at(x)) if a else 0
        out += [r"\begin{scope}", rf"\clip ({left},{bottom}) rectangle ({right},{top});"]
        if graph.inverse:
            size = abs(float(graph.inverse))
            for side in (1, -1):  # 図の端から端まで、点の間隔が等しい比になるようにとる
                xs = [side * (size / 7) * (49 / size) ** (i / 40) for i in range(41)]
                dots = " ".join(f"({x:.4f},{float(graph.inverse) / x:.4f})" for x in xs)
                out.append(rf"\draw[line width=1pt] plot[smooth] coordinates {{{dots}}};")
        elif a:  # 放物線は3次ベジエ曲線で正確に表せる
            out.append(rf"\draw[line width=1pt] ({-x:.4f},{y:.4f}) .. controls ({-x / 3:.4f},{-y / 3:.4f}) "
                       rf"and ({x / 3:.4f},{-y / 3:.4f}) .. ({x:.4f},{y:.4f});")
        else:
            out.append(rf"\draw[line width=1pt] ({left},{b * left + c:.4f}) -- ({right},{b * right + c:.4f});")
        out.append(r"\end{scope}")
    if answers:
        out += [rf"\fill ({x},{y}) circle[radius=2pt];" for x, y in graph.points]
    return "\n".join(out + [r"\end{tikzpicture}"])


def _graph_cell(number: int, item: Item, answers: bool, show_rating: str) -> str:
    steps = item.problem.steps
    head = rf"({number})\enspace "
    if not item.problem.graph.shown:
        head += f"$y={steps[0].rhs}$"
        steps = steps[1:]
    if show_rating != "none" and (answers or show_rating == "both"):
        head += rf"\quad {{\footnotesize 難易度 {item.rating}}}"
    lines = []
    for i, step in enumerate(steps):
        if step.text:
            lines.append(step.text)
            if step.table:
                xs, ys = (" & ".join(f"{v}" for v in row) for row in zip(*step.table))
                lines.append(rf"\quad$\begin{{array}}{{c|{'c' * len(step.table)}}}x & {xs}\\\hline y & {ys}"
                             r"\end{array}$")
        else:
            formula = f"{step.lhs}={step.rhs}"
            formula = rf"\boldsymbol{{{formula}}}" if i == len(steps) - 1 else formula
            lines.append(rf"\quad${formula}$" + (rf"\quad{{\footnotesize {step.note}}}" if step.note else ""))
    body = ("\\begin{minipage}[t]{\\linewidth}\\small\n" + "\\\\[1mm]\n".join(lines)
            + "\n\\end{minipage}")
    head, body = (t.replace(r"\frac", r"\dfrac") for t in (head, body))
    return ("\\begin{minipage}[t]{0.48\\textwidth}\n" + rf"\rule[-3.5mm]{{0pt}}{{8mm}}{head}\par" + "\n"
            + _figure(item.problem.graph, answers) + "\\par\\vspace{1mm}\n"
            + (body if answers else rf"\phantom{{{body}}}") + "\n\\end{minipage}")


def _words_cell(number: int, item: Item, answers: bool, show_rating: str) -> str:
    """文章や図で条件を示す問題。文章、図、解答の順に縦に並べる。"""
    problem = item.problem
    head = rf"({number})\enspace {problem.head}"
    if show_rating != "none" and (answers or show_rating == "both"):
        head += rf"\quad {{\footnotesize 難易度 {item.rating}}}"
    lines = []
    for is_text, steps in groupby(problem.steps, key=lambda step: bool(step.text)):
        if is_text:
            lines += [step.text for step in steps]
            continue
        rows = []
        for step in steps:
            formula = [step.lhs, step.rhs]
            if step is problem.steps[-1]:
                formula = [rf"\boldsymbol{{{side}}}" if side else "" for side in formula]
            row = f"{formula[0]} & {{}}={formula[1]}" if step.rhs else f"& {{{formula[0]}}}"
            row += (("" if step.unit.startswith("{}") else r"\,") + step.unit if step.unit else "") + (rf"\quad \text{{\footnotesize {step.note}}}" if step.note else "")
            rows.append(row)
        gap = " \\\\[1.5mm]\n" if any(r"\frac" in row for row in rows) else " \\\\[0.5mm]\n"
        lines.append("\\quad$\\begin{aligned}[t]\n" + gap.join(rows) + "\n\\end{aligned}$")
    body = ("\\begin{minipage}[t]{\\linewidth}\\small\n" + "\\\\[1mm]\n".join(lines) + "\n\\end{minipage}")
    figure = ""
    if problem.figure:
        figure = ("{\\centering\n\\begin{tikzpicture}[line width=0.5pt]\n"
                  + "\n".join(problem.figure.tikz) + "\n\\end{tikzpicture}\\par}\\vspace{2.5mm}\n")
    return ("\\begin{minipage}[t]{0.48\\textwidth}\n" + head + "\\par\\vspace{1.5mm}\n" + figure
            + (body if answers else rf"\phantom{{{body}}}") + "\n\\end{minipage}")


def _system_cell(number: int, item: Item, answers: bool, show_rating: str) -> str:
    """連立方程式。問題の下に、つながった式をまとめて等号でそろえて並べる。"""
    def braces(step):
        rows = r" \\ ".join(f"{left}={right} & \\cdots\\text{{{mark}}}"
                            for (left, right), mark in zip(step.system, step.marks))
        rows = rows.replace(r"\frac", r"\dfrac").replace(r"\\", r"\\[1mm]" if r"\frac" in rows else r"\\")
        return rf"$\begin{{cases}}{rows}\end{{cases}}$"

    first, *steps, last = item.problem.steps
    lines = []
    blocks = []  # 式の番号付きの組、1つ目の文字を求める部分、代入してもう1つを求める部分
    for step in steps:
        if step.system or not blocks or blocks[-1][0].system or "substitute_value" in step.ops:
            blocks.append([])
        blocks[-1].append(step)
    for block in blocks:
        if block[0].system:
            lines.append(r"\quad" + braces(block[0]))
        else:
            rows = [f"{s.lhs} & {{}}={s.rhs}" + (rf"\enspace \text{{\footnotesize {s.note}}}" if s.note else "")
                    for s in block]
            lines.append("\\quad$\\begin{aligned}[t]\n" + " \\\\[-0.7mm]\n".join(rows) + "\n\\end{aligned}$")
    (x, a), (y, b) = last.system
    answer = rf"({a},\ {b})" if item.problem.type_id.endswith(".intersection") else rf"{x}={a},\ {y}={b}"
    lines.append(rf"\rule{{0pt}}{{4.6mm}}\quad$\boldsymbol{{{answer}}}$")
    body = "\\\\[2mm]\n".join(lines)
    head = rf"({number})\enspace " + (braces(first) if first.system else f"${first.lhs}={first.rhs}$")
    if show_rating != "none" and (answers or show_rating == "both"):
        head += rf"\quad{{\footnotesize 難易度 {item.rating}}}"
    body = "\\begin{minipage}[t]{\\linewidth}\n" + body + "\n\\end{minipage}"
    return ("\\begin{minipage}[t]{0.49\\textwidth}\n" + head + "\\\\[2mm]\n"
            + (body if answers else rf"\phantom{{{body}}}") + "\n\\end{minipage}")


def _calculation_cell(number: int, item: Item, answers: bool, show_rating: str) -> str:
    """計算の問題。問題の式の下に、等号を左にそろえて並べる。"""
    first, *steps = item.problem.steps
    lines = ["{" + first.lhs + "}"]  # 波かっこがないと、先頭の - がひき算の間隔になる
    if show_rating != "none":
        mark = rf"\quad \text{{\footnotesize 難易度 {item.rating}}}"
        lines[0] += mark if answers or show_rating == "both" else rf"\phantom{{{mark}}}"
    for step in steps:
        rhs = rf"\boldsymbol{{{step.rhs}}}" if step is steps[-1] else step.rhs
        line = "{}=" + rhs + (rf"\enspace\, \text{{\footnotesize {step.note}}}" if step.note else "")
        lines.append(line if answers else rf"\phantom{{{line}}}")
    lines = [re.sub(r"\(([^()]*\\frac[^()]*)\)", r"\\left(\1\\right)", line) for line in lines]
    gap = " \\\\[2mm]\n" if any(r"\frac" in line for line in lines) else " \\\\[1.2mm]\n"
    head = rf"{item.problem.head}\\[1.2mm]\hspace*{{2em}}" if item.problem.head else ""
    return ("\\begin{minipage}[t]{0.49\\textwidth}\n" + rf"({number})\enspace {head}" + "$\\begin{aligned}[t]\n"
            + gap.join("& " + line for line in lines) + "\n\\end{aligned}$\n\\end{minipage}")


def _cell(number: int, item: Item, answers: bool, show_rating: str) -> str:
    if item.problem.graph:
        return _graph_cell(number, item, answers, show_rating)
    if item.problem.steps[-1].system:
        return _system_cell(number, item, answers, show_rating)
    if item.problem.is_words:
        return _words_cell(number, item, answers, show_rating)
    if item.problem.is_calculation:
        return _calculation_cell(number, item, answers, show_rating)
    rows = []
    last = len(item.problem.steps) - 1
    # 説明は縦にそろえる。長い行を含む問題では、はみ出さないように式のすぐ右へ置く
    inline = any(step.note_above or OR in step.rhs or "complete_square" in step.ops for step in item.problem.steps)
    for i, step in enumerate(item.problem.steps):
        rhs = rf"\boldsymbol{{{step.rhs}}}" if i == last else step.rhs
        lhs = rf"\boldsymbol{{{step.lhs}}}" if i == last else step.lhs
        cells = [lhs, "{}=" + rhs, rf"\text{{\footnotesize {step.note}}}" if step.note else ""]
        if i and not answers:
            cells = [rf"\phantom{{{c}}}" if c else "" for c in cells]
        if i == 0 and show_rating != "none":  # 問題の行は説明欄が空いている
            mark = rf"\text{{\footnotesize {step.note}\quad 難易度 {item.rating}}}"
            cells[2] = mark if answers or show_rating == "both" else rf"\phantom{{{mark}}}"
        if step.note_above:
            above = rf"\text{{\footnotesize {step.note}}}"
            cells[2] = ""
            rows.append(rf" & \quad {above if answers else rf'\phantom{{{above}}}'} \\[1.2mm]")
        end = "" if i == last else r" \\[3mm]" if r"\frac" in step.lhs + step.rhs else r" \\[1.2mm]"
        gap = " && " if not inline else r"\quad " if cells[2] else ""
        rows.append(f"{cells[0]} & {cells[1]}{gap}{cells[2]}{end}")
    body = "\n".join(rows)
    label = rf"({number})\enspace "
    return ("\\begin{minipage}[t]{0.49\\textwidth}\n" + label
            + "$\\begin{aligned}[t]\n" + body + "\n\\end{aligned}$\n\\end{minipage}")


def _title(infos) -> str:
    """学年と単元名。名前や得点の欄に届く長さなら、単元名を並べずに「まとめ」とする。"""
    units = {}
    for info in infos:
        units.setdefault(info.grade, {})[info.unit] = None
    title = "・".join(f"{grade} {'・'.join(names)}" for grade, names in sorted(units.items()))
    if len(title.replace("$", "").replace("^", "")) <= 18:
        return title
    return "〜".join(dict.fromkeys((min(units), max(units)))) + " まとめ"


def render(sheet: Sheet, answers: bool) -> str:
    infos = [TYPES[t] for t in sheet.request.types]
    title = _title(infos)
    fields = r"\hfill \smash{解答}" if answers else (
        r"\hfill \smash{\small \blank{8mm}月\blank{8mm}日\quad 名前\blank{42mm}\quad 得点\blank{10mm}／"
        + str(len(sheet.items)) + "}")
    has_graph = any(item.problem.graph for item in sheet.items)  # 図は場所をとるので間を詰める
    has_system = any(item.problem.steps[-1].system for item in sheet.items)
    groups = []
    numbered = enumerate(sheet.items, 1)
    for instruction, group in groupby(numbered, key=lambda pair: TYPES[pair[1].problem.type_id].instruction):
        cells = [_cell(i, item, answers, sheet.request.show_rating) for i, item in group]
        rows = ["\\noindent\n" + "\\hfill\n".join(cells[i:i + 2]) + "\\par"
                for i in range(0, len(cells), 2)]
        groups.append(instruction + "\\par\\nopagebreak\\vspace{" + ("1mm" if has_graph else "4mm") + "}\n"
                      + ("\n\\vspace{" + ("1mm" if has_system else "4mm") + " plus 1fill}\n").join(rows))
    notice = rf"\fancyfoot[L]{{\scriptsize {_NOTICE}}}" + "\n" if answers else ""
    return (notice
            + rf"\fancyfoot[R]{{\scriptsize 番号 {sheet.request.seed}（版 {sheet.points_version}）\quad \thepage}}" + "\n"
            + rf"\rule[-1.5mm]{{0pt}}{{6mm}}\smash{{\large\bfseries {title}}}{fields}\par" + "\n"
            + "\\vspace{1mm}\\hrule\\vspace{3mm}\n"
            + ("\n\\vspace{" + ("1mm" if has_graph else "4mm") + " plus 1fill}\n").join(groups)
            + "\n\\vspace{0mm plus 1fill}\n")
