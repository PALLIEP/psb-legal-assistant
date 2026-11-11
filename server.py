"""Small local HTTP interface; Python standard library only."""
from __future__ import annotations
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from assistant_core import Assistant


def make_handler(assistant):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, content_type="application/json; charset=utf-8"):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            elif isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.send(200, Path(__file__).with_name("index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/health":
                self.send(200, {"mode": assistant.mode, "documents": len(assistant.kb.documents),
                    "chunks": len(assistant.kb.chunks), "filtered_lines": sum(d.removed_lines for d in assistant.kb.documents.values())})
            elif self.path.startswith("/api/documents/"):
                doc = assistant.kb.documents.get(self.path.rsplit("/", 1)[-1])
                if doc:
                    self.send(200, {"title": doc.title, "name": doc.name, "text": doc.text, "filtered_lines": doc.removed_lines})
                else:
                    self.send(404, {"error": "Документ не найден"})
            else:
                self.send(404, {"error": "Страница не найдена"})

        def do_POST(self):
            if self.path != "/api/chat":
                return self.send(404, {"error": "Маршрут не найден"})
            # Block cross-origin requests that could consume a configured model API.
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + self.headers.get("Host", ""):
                return self.send(403, {"error": "Запрос с другого сайта запрещен"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 120_000:
                    raise ValueError("Неверный размер запроса")
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("Нужен JSON-объект")
                self.send(200, assistant.answer(data.get("question", "")))
            except (ValueError, TypeError, UnicodeError) as exc:
                self.send(400, {"error": str(exc)})
            except Exception:
                self.send(500, {"error": "Ошибка обработки запроса"})

        def log_message(self, *args):
            pass  # Never log questions, document contents or API keys.
    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--kb", default="data/knowledge-base.zip")
    parser.add_argument("--mode", choices=("offline", "llm"), default=os.getenv("ASSISTANT_MODE", "offline"))
    args = parser.parse_args()
    app = Assistant(args.kb, args.mode)
    print(f"Чат: http://{args.host}:{args.port}; режим: {args.mode}", flush=True)
    ThreadingHTTPServer((args.host, args.port), make_handler(app)).serve_forever()
