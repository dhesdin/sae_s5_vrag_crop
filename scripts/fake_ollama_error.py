"""Fake Ollama server: answers every request with the same HTTP error, to demo the error handling.

Usage: python scripts/fake_ollama_error.py [status] [port]    (default: 500 on port 11500)

Demo in Docker (full procedure and results: docs/essais/essai-11-erreurs-ollama.md):
    docker compose up -d --build
    docker run --rm -d --name fake-ollama --network sae_s5_vrag_crop_default sae_s5_vrag_crop-backend python scripts/fake_ollama_error.py 500
    then set VCROP_OLLAMA_URL=http://fake-ollama:11500 in .env and run: docker compose up -d backend
    stop it with: docker stop fake-ollama, and put the real URL back in .env
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

STATUS = int(sys.argv[1]) if len(sys.argv) > 1 else 500
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 11500

# same body shape as a real Ollama error: {"error": "..."}
MESSAGES = {
    404: "model 'demo' not found, try pulling it first",
    500: "model requires more system memory (12.0 GiB) than is available (4.0 GiB)",
}


class ErrorHandler(BaseHTTPRequestHandler):
    def _answer(self) -> None:
        # read the request body first, otherwise the client may see a reset connection
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = json.dumps({"error": MESSAGES.get(STATUS, "demo error")}).encode()
        self.send_response(STATUS)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = _answer
    do_POST = _answer


if __name__ == "__main__":
    print(f"Fake Ollama answering HTTP {STATUS} on port {PORT} (Ctrl+C to stop)", flush=True)
    HTTPServer(("0.0.0.0", PORT), ErrorHandler).serve_forever()
