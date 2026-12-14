import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class AskHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/ask":
            self.send_json(404, {"error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                raise ValueError("Missing request body")
            payload = json.loads(self.rfile.read(length))
            query = payload["query"]
            if not isinstance(query, str) or not query.strip():
                raise ValueError("Invalid query")
            query.encode("utf-8")
        except (ValueError, KeyError, TypeError):
            self.send_json(400, {"error": "query must be a non-empty string"})
            return

        request = Request(
            self.server.completions_url,
            data=json.dumps({
                "model": self.server.model,
                "messages": [{"role": "user", "content": query}],
            }).encode("utf-8"),
            headers=self.server.upstream_headers,
            method="POST",
        )
        try:
            with build_opener(NoRedirects()).open(request, timeout=60) as response:
                answer = json.load(response)["choices"][0]["message"]["content"]
            if not isinstance(answer, str):
                raise ValueError("Expected text in completion")
            answer.encode("utf-8")
        except (URLError, OSError, ValueError, KeyError, IndexError, TypeError):
            self.send_json(502, {"error": "Invalid or unavailable LLM response"})
            return

        self.send_json(200, {"answer": answer})


def main():
    base_url = os.environ.get("OPENAI_BASE_URL", "").strip().rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "").strip()
    if not base_url.startswith(("http://", "https://")) or not model:
        raise SystemExit("Set OPENAI_BASE_URL (http/https) and OPENAI_MODEL")

    headers = {"Content-Type": "application/json"}
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    with ThreadingHTTPServer(("0.0.0.0", 5555), AskHandler) as server:
        server.completions_url = f"{base_url}/chat/completions"
        server.model = model
        server.upstream_headers = headers
        print("Listening on port 5555", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
