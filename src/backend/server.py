from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import json
import os
import sys
import webbrowser
import base64
import binascii
from .retrieval_api import neural_status, retrieve_request, benchmark_request

from .config import ROOT, generation_status
from .generation import generate, GenerationError


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, dict):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.reply(200, (ROOT / "dist/AEGIS_AI.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/status":
            self.reply(200, {**generation_status(), "neural_dependencies": neural_status()})
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if self.path not in ("/api/generate", "/api/retrieve", "/api/benchmark", "/api/extract"):
            return self.reply(404, {"error": "Not found"})
        try:
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, {"error": "Use application/json."})
            length = int(self.headers.get("Content-Length", "0"))
            limit = 12_000_000 if self.path == "/api/extract" else 30_000
            if length <= 0 or length > limit:
                return self.reply(413, {"error": "Invalid request size."})
            data = json.loads(self.rfile.read(length))
            if self.path == "/api/generate":
                self.reply(200, generate(data))
            elif self.path == "/api/retrieve":
                self.reply(200, retrieve_request(data))
            elif self.path == "/api/benchmark":
                self.reply(200, benchmark_request())
            else:
                from src.rag.documents import extract_document, split_clauses

                if (
                    not isinstance(data, dict)
                    or not isinstance(data.get("filename"), str)
                    or not isinstance(data.get("content"), str)
                ):
                    return self.reply(400, {"error": "Invalid document request."})
                doc = extract_document(
                    data["filename"], base64.b64decode(data["content"], validate=True)
                )
                self.reply(200, {**doc, "clauses": split_clauses(doc)})
        except GenerationError as exc:
            self.reply(exc.status, {"error": str(exc)})
        except ImportError:
            self.reply(503, {"error": "Install requirements-rag.txt for this feature."})
        except (ValueError, TypeError, binascii.Error) as exc:
            self.reply(400, {"error": str(exc)[:240] or "Invalid request."})
        except Exception:
            self.reply(400, {"error": "Cannot process the submitted file or request."})


def main():
    port = int(os.getenv("PORT", "8765"))
    url = f"http://127.0.0.1:{port}"
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"AEGIS AI → {url}", flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        server.serve_forever()
