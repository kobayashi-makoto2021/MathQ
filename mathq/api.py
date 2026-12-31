"""HTTP の API。自分の PC の中だけで動かす。"""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .build import OUTPUT, BuildError, build, keep_ready
from .catalog import TYPES
from .sheet import RequestError, describe, make_sheet, parse_request

HOST = "127.0.0.1"
PORT = 8000
_MAX_BODY = 64 * 1024
_FILE = re.compile(r"/files/([0-9a-f]{16})/(problems|answers)\.pdf")


class Handler(BaseHTTPRequestHandler):
    output = OUTPUT

    def do_GET(self):
        if self.path == "/types":
            return self._json(200, {"types": [t.public() for t in TYPES.values()]})
        match = _FILE.fullmatch(self.path)
        if match:
            path = self.output / match[1] / f"{match[2]}.pdf"
            if path.is_file():
                return self._send(200, "application/pdf", path.read_bytes())
        self._error(404, "見つかりません。")

    def do_POST(self):
        self.close_connection = True
        if self.path != "/sheets":
            return self._error(404, "見つかりません。")
        # ほかのサイトのページから勝手に呼ばれるのを防ぐため、JSON だけを受け付ける
        if self.headers.get_content_type() != "application/json":
            return self._error(415, "Content-Type を application/json にしてください。")
        length = self.headers.get("Content-Length", "")
        if not (length.isascii() and length.isdigit()) or int(length) > _MAX_BODY:
            return self._error(413, "依頼の大きさが正しくありません。")
        try:
            sheet = make_sheet(parse_request(json.loads(self.rfile.read(int(length)))))
            sheet_id = build(sheet, self.output)
        except (ValueError, RecursionError):
            return self._error(400, "JSON として読み取れません。")
        except RequestError as error:
            return self._error(400, str(error))
        except BuildError as error:
            return self._error(500, str(error))
        self._json(200, {
            "problems_pdf": f"/files/{sheet_id}/problems.pdf",
            "answers_pdf": f"/files/{sheet_id}/answers.pdf",
            **describe(sheet),
        })

    def _error(self, status, message):
        self._json(status, {"error": message})

    def _json(self, status, data):
        self._send(status, "application/json; charset=utf-8",
                   json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))

    def _send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(port: int = PORT, ready: int = 1) -> None:
    with ThreadingHTTPServer((HOST, port), Handler) as server:
        print(f"MathQ: http://{HOST}:{port} （終了は Ctrl+C）")
        keep_ready(ready)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
