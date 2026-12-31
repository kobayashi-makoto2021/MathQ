"""TeX を LuaLaTeX で PDF にする。

LuaLaTeX は、日本語やフォントの準備に10秒ほどかかる。API では、準備を済ませたものを
待機させておき、依頼が来たら本文だけを渡す。1つの LuaLaTeX は PDF を1つ作って終わる。
"""
import atexit
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .sheet import Sheet, describe
from .tex import PREAMBLE, render

OUTPUT = Path(__file__).resolve().parent.parent / "output"
NAMES = {"problems": False, "answers": True}
_TIMEOUT = 600  # インストール後の1回目は、フォントの登録に数分かかる


class BuildError(Exception):
    pass


def find_lualatex() -> str:
    """環境変数 MATHQ_LUALATEX、検索パス、TeX Live の標準の場所の順に探す。"""
    candidates = [os.environ.get("MATHQ_LUALATEX"), shutil.which("lualatex")]
    if os.name == "nt":
        candidates += sorted(map(str, Path("C:/texlive").glob("2*/bin/*/lualatex.exe")), reverse=True)
    for path in candidates:
        if path and Path(path).is_file():
            return path
    raise BuildError("lualatex が見つかりません。TeX Live をインストールしてください。")


class _Worker:
    """本文を待っている LuaLaTeX。"""

    def __init__(self):
        lualatex = find_lualatex()
        self.folder = Path(tempfile.mkdtemp(prefix="mathq_"))
        (self.folder / "main.tex").write_text(PREAMBLE, encoding="utf-8")
        self.process = subprocess.Popen(
            [lualatex, "--no-shell-escape", "--interaction=nonstopmode", "--halt-on-error", "main.tex"],
            cwd=self.folder, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def alive(self) -> bool:
        return self.process.poll() is None

    def compile(self, body: str, target: Path) -> None:
        try:
            (self.folder / "body.tex").write_text(body, encoding="utf-8")
            try:
                self.process.communicate(b"go\n", timeout=_TIMEOUT)
            except subprocess.TimeoutExpired:
                raise BuildError(f"PDF の作成が {_TIMEOUT} 秒で終わりませんでした。") from None
            if self.process.returncode:
                log = self.folder / "main.log"
                text = log.read_text(encoding="utf-8", errors="replace")[-1500:] if log.is_file() else ""
                raise BuildError(f"PDF を作れませんでした。\n{text}")
            shutil.move(self.folder / "main.pdf", target)
        finally:
            self.close()

    def close(self) -> None:
        if self.alive():
            self.process.kill()
        self.process.wait()
        if self.process.stdin:
            self.process.stdin.close()
        shutil.rmtree(self.folder, ignore_errors=True)


_ready: deque[_Worker] = deque()
_lock = threading.Lock()
_keep = 0


def keep_ready(sets: int = 1) -> None:
    """sets 組（1組は PDF 2つ分）の LuaLaTeX を待機させておく。0 ならすべて終わらせる。"""
    global _keep
    with _lock:
        _keep = sets * len(NAMES)
    _refill()


def _refill() -> None:
    with _lock:
        while len(_ready) > _keep:
            _ready.pop().close()
        while len(_ready) < _keep:
            _ready.append(_Worker())


def _take() -> _Worker:
    with _lock:
        while _ready:
            worker = _ready.popleft()
            if worker.alive():
                return worker
            worker.close()
    return _Worker()


atexit.register(keep_ready, 0)


def build(sheet: Sheet, output: Path = OUTPUT) -> str:
    """2つの PDF を作り、置き場所の ID を返す。同じ内容なら作り直さない。"""
    bodies = {name: render(sheet, answers) for name, answers in NAMES.items()}
    key = json.dumps([describe(sheet), PREAMBLE, bodies], sort_keys=True)
    sheet_id = hashlib.sha256(key.encode()).hexdigest()[:16]
    target = output / sheet_id
    if not all((target / f"{name}.pdf").is_file() for name in NAMES):
        workers = [_take() for _ in NAMES]
        target.mkdir(parents=True, exist_ok=True)
        try:
            with ThreadPoolExecutor() as pool:
                list(pool.map(lambda job: job[0].compile(bodies[job[1]], target / f"{job[1]}.pdf"),
                              zip(workers, NAMES)))
        finally:
            _refill()  # 次の依頼のための準備は、PDF ができてから始める
    return sheet_id
