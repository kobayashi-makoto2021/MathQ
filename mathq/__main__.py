import argparse

from .api import PORT, serve

parser = argparse.ArgumentParser(prog="python -m mathq", description="MathQ の API を起動する")
parser.add_argument("--port", type=int, default=PORT)
parser.add_argument("--ready", type=int, choices=range(5), default=1,
                    help="待機させる LuaLaTeX の組数。1組につきメモリを約1.3GB使う")
args = parser.parse_args()
serve(args.port, args.ready)
