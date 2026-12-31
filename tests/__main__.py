"""すべてのテストを、1件ずつ別のプロセスに分けて並列で動かす。"""
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor


def names(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from names(test)
        else:
            yield test.id()


def run(name):
    return name, subprocess.run([sys.executable, "-m", "unittest", name], capture_output=True)


tests = list(names(unittest.defaultTestLoader.discover("tests", top_level_dir=".")))
failed = 0
with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
    for name, result in pool.map(run, tests):
        output = result.stderr.decode("utf-8", "replace")
        state = "NG" if result.returncode else "省略" if "skipped=" in output else "OK"
        print(state, name)
        if result.returncode:
            failed += 1
            print(output)
print(f"{len(tests)} 件中 {failed} 件失敗")
sys.exit(bool(failed))
