"""Serve the extracted Containers assets at NeoCloud's app mount."""

from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread
from urllib.parse import urlsplit

MOUNT = "/apps/containers"


@contextmanager
def serve(public_dir, api):
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            return super().translate_path(path.removeprefix(MOUNT))

        def log_message(self, *_):
            pass

        def dispatch(self):
            path = urlsplit(self.path).path
            if self.command == "GET" and path in (MOUNT, f"{MOUNT}/"):
                # The installed app serves both forms directly.
                self.path = f"{MOUNT}/index.html"
                return super().do_GET()
            if path.startswith(f"{MOUNT}/api/"):
                size = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(size)) if size else None
                status, result = api.reply(self.command, path.removeprefix(MOUNT), data, self.headers)
                body = json.dumps(result).encode("utf-8") if result is not None else b""
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.command == "GET" and path.startswith(f"{MOUNT}/"):
                return super().do_GET()
            self.send_error(404)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = dispatch

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=public_dir)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}{MOUNT}"
        finally:
            server.shutdown()
            thread.join()



CODE = "aB1c" * 16
WRONG_CODE = "d4" * 32
SCOPE = {"owner": "browser-test", "label": "neoc.containers.scope", "value": "browser"}
CONTAINER_ID = "0123456789abcdef" * 4
NAME = "scoped-browser-worker"
IMAGE = "docker.io/library/" + "longsegment" * 16 + ":latest"
OFFLINE = "The Docker provider is not answering."
DUPLICATE = "A recipe already uses this image name."
RECIPE_REFUSAL = "Recipes are temporarily unavailable."
ROW = {
    "id": CONTAINER_ID, "name": NAME, "image": IMAGE, "image_id": "sha256:" + "3f" * 32,
    "created": "2026-12-08T15:42:00Z", "state": "running",
    "labels": {SCOPE["label"]: SCOPE["value"]}, "network_mode": "none",
}
DETAIL = {
    **ROW, "running": True, "exit_code": 0, "started_at": "2026-12-08T15:42:01Z",
    "finished_at": "0001-01-01T00:00:00Z", "restart_policy": "no", "privileged": False,
    "read_only_rootfs": True, "cap_drop": ["ALL"], "mounts": 0, "published_ports": 0,
}
REFUSED = {"error": OFFLINE, "code": "docker-provider-unavailable", "reason": "unreachable"}


class ContainersAPI:
    def __init__(self):
        self.requests = []
        self.unexpected = []
        self.recipes = {}
        self.next_id = 1
        self.docker_reply = Event()
        self.docker_reply.set()
        self.offline = False
        self.empty = False
        self.refuse_next_recipe = False

    def reply(self, method, path, data, headers):
        authorization = headers.get("Authorization")
        accepted = authorization == f"Bearer {CODE}"
        self.requests.append((method, path, accepted, authorization is not None))
        if method == "GET" and path == "/api/health":
            return 200, {"status": "ok"}
        workspace = path.startswith("/api/workspace/")
        if workspace:
            if authorization:
                self.unexpected.append(("Docker credential on a workspace request", path))
            path = path.replace("/api/workspace/", "/api/", 1)
        if path == "/api/recipes" or path.startswith("/api/recipes/"):
            if authorization is not None:
                self.unexpected.append(("Docker credential on a recipe request", path))
            if method != "GET" and headers.get("X-Workspace-Request") != "1":
                return 403, {"error": "Open Containers from the configured workspace origin."}
            return self.recipe_reply(method, path, data)
        if method == "GET" and path in ("/api/docker", "/api/containers", f"/api/containers/{CONTAINER_ID}"):
            if not workspace and not accepted:
                return 401, {"error": "Enter the application access code.", "code": "unauthorized"}
            if not self.docker_reply.wait(timeout=10):
                self.unexpected.append(("Fixture response gate timed out", path))
                return 503, REFUSED
            if self.offline:
                return 503, REFUSED
            if path == "/api/docker":
                return 200, {
                    "status": "ok", "scope": SCOPE, "operations": ["list", "inspect"],
                    "docker": {"state": "reachable", "version": "29.9.1", "endpoint": "unix:///run/docker.sock"},
                    "counters": {"health": 1, "list": 0, "inspect": 0},
                }
            if path == "/api/containers":
                return 200, {"scope": SCOPE, "containers": [] if self.empty else [ROW]}
            return 200, {"scope": SCOPE, "container": DETAIL}
        self.unexpected.append((method, path))
        return 501, {"code": "docker-operation-not-supported", "error": "Only list and inspect are supported."}

    def recipe_reply(self, method, path, data):
        if path == "/api/recipes":
            if method == "GET":
                return 200, {"recipes": list(self.recipes.values())}
            if method == "POST":
                return self.save(data)
        tail = path.removeprefix("/api/recipes/")
        if tail.isascii() and tail.isdecimal():
            ident = int(tail)
            if ident not in self.recipes:
                return 404, {"error": "This recipe no longer exists."}
            if method == "GET":
                return 200, self.recipes[ident]
            if method == "PUT":
                return self.save(data, ident)
            if method == "DELETE":
                del self.recipes[ident]
                return 204, None
        self.unexpected.append((method, path))
        return 501, {"code": "docker-operation-not-supported", "error": "Recipe builds are unavailable."}

    def save(self, data, ident=None):
        assert set(data) == {"name", "dockerfile"}
        if self.refuse_next_recipe:
            self.refuse_next_recipe = False
            return 503, {"error": RECIPE_REFUSAL}
        # The only alias pair in the scenario. Canonicalisation itself is tested
        # by the real NeoCloud API acceptance checks.
        aliases = {"alpine", "docker.io/library/alpine:latest"}
        name = data["name"].strip()
        if any(
            recipe["name"] in aliases and name in aliases
            for key, recipe in self.recipes.items() if key != ident
        ):
            return 409, {"error": DUPLICATE, "field": "name"}
        if not name or not data["dockerfile"].strip():
            raise AssertionError("Blank fields should not reach the fixture")
        if ident is None:
            recipe_id = self.next_id
            self.next_id += 1
        else:
            recipe_id = ident
        self.recipes[recipe_id] = {"id": recipe_id, "name": name, "dockerfile": data["dockerfile"]}
        return (201 if ident is None else 200), self.recipes[recipe_id]
