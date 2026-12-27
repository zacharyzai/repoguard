"""Serve one local RepoGuard review workspace on loopback."""

import argparse
import asyncio
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from app.config import MODEL_NAME, OLLAMA_HOST
from app.llm.ollama_client import OllamaClient
from app.main import checked_diff, review_context
from app.mcp.client import inspect_repository
from app.mcp.repository_tools import Repository
from app.validation import format_static, static_review

ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/dashboard.js": ("dashboard.js", "text/javascript"),
}


def snapshot(
    root: Path, path: str, diff: bool, references: bool
) -> tuple[str, str, str, dict | None]:
    """Only the MCP server decides whether a source read is allowed."""
    code = asyncio.run(inspect_repository(root, path, diff=diff, checks=diff))
    evidence = None
    versions = []
    if diff and code.strip():
        code, evidence = checked_diff(code)
        versions = [evidence.get("head_sha256"), evidence["sha256"]]
    if not code.strip() and not diff:
        raise ValueError("Source file is empty")
    context = ""
    if references and code.strip():
        context = review_context(root, path, code, diff=diff)
    payload = json.dumps([path, diff, code, context, *versions]).encode()
    return code, context, hashlib.sha256(payload).hexdigest(), evidence


def preview(root: Path, path: str, diff: bool, references: bool) -> dict:
    code, context, digest, _ = snapshot(root, path, diff, references)
    return {
        "code": code,
        "references": [json.loads(line) for line in context.splitlines()],
        "snapshot": digest,
    }


def review(root: Path, path: str, diff: bool, references: bool, expected: str) -> dict:
    code, context, digest, evidence = snapshot(root, path, diff, references)
    if digest != expected:
        raise ValueError("File or references changed. Refresh the preview and retry.")
    if not code.strip():
        raise ValueError("No changes since HEAD.")
    if evidence is None:
        evidence = static_review(code)
    try:
        client = OllamaClient()
        analyze = client.analyze_diff if diff else client.analyze_code
        findings = analyze(code, source_name=path, context=context)
    except RuntimeError:
        # Keep completed static observations available when inference fails.
        findings = "Model review unavailable. Check the local Ollama service."
    return {
        "findings": findings,
        "origin": "model-suspected",
        "ruff": evidence,
        "static_report": format_static(evidence),
        "status": "UNVERIFIED",
    }


def make_server(root: Path, port: int) -> ThreadingHTTPServer:
    repo = Repository(root)
    workspace = hashlib.sha256(str(repo.root).encode()).hexdigest()
    lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            """Avoid logging repository paths and request bodies."""

        def send(self, body: bytes, mime: str, status: int = 200):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
                "object-src 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def respond(self, data: dict, status: int = 200):
            self.send(json.dumps(data).encode(), "application/json", status)

        def authorized(self) -> bool:
            host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != host:
                return False
            if self.command == "POST":
                return (self.headers.get("Origin") == f"http://{host}"
                        and self.headers.get("Content-Type") == "application/json")
            return True

        def do_GET(self):
            if not self.authorized():
                return self.respond({"error": "Local access only"}, 403)
            if self.path in ASSETS:
                name, mime = ASSETS[self.path]
                asset = Path(__file__).parent / "web" / "dist" / name
                if not asset.is_file():
                    return self.send(
                        b"Build first: cd frontend && npm ci && npm run build",
                        "text/plain", 503,
                    )
                return self.send(asset.read_bytes(), mime)
            if self.path == "/api/files":
                return self.respond({
                    "files": repo.list_files(), "root": repo.root.name,
                    "model": MODEL_NAME,
                    "workspace": workspace,
                })
            self.respond({"error": "Unknown route"}, 404)

        def do_POST(self):
            if not self.authorized():
                return self.respond({"error": "Local access only"}, 403)
            if self.path not in ("/api/preview", "/api/review"):
                return self.respond({"error": "Unknown route"}, 404)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8192:
                    raise ValueError("Invalid request size")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Expected an object")
                path = data.get("path")
                diff, refs = data.get("diff"), data.get("references")
                if (
                    not isinstance(path, str) or not isinstance(diff, bool)
                    or not isinstance(refs, bool)
                ):
                    raise ValueError("Invalid review settings")
                if self.path == "/api/preview":
                    result = preview(repo.root, path, diff, refs)
                else:
                    if not lock.acquire(blocking=False):
                        return self.respond({"error": "A review is in progress."}, 409)
                    try:
                        result = review(
                            repo.root, path, diff, refs, data.get("snapshot")
                        )
                    finally:
                        lock.release()
                self.respond(result)
            except (ValueError, RuntimeError) as error:
                self.respond({"error": str(error)}, 400)
            except (OSError, ExceptionGroup, RecursionError):
                self.respond({"error": "Repository read failed. Please refresh."}, 500)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    host = urlsplit(OLLAMA_HOST if "://" in OLLAMA_HOST else "//" + OLLAMA_HOST)
    if host.hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("Dashboard requires a loopback OLLAMA_HOST")
    with make_server(args.root, args.port) as server:
        print(f"RepoGuard http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
