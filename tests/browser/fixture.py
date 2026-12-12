"""Serve the extracted Containers assets at NeoCloud's app mount."""

from contextlib import contextmanager
from functools import partial
import hashlib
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

# A provider that also reads logs and inventory and starts, stops and restarts containers: the platform capability the
# approved card shows and the qualified provider lacks (NEOC-615). The UI is gated on these operations.
CAPABLE_OPERATIONS = ["list", "inspect", "logs", "start", "stop", "restart", "create", "connect", "images", "volumes", "networks"]
LOCAL_DOCKER = "unix:///run/docker.sock"
COMPOSE = "com.docker.compose.project"


def design(name, image, state, status, ports=(), stack=None):
    """A container of the approved card: its state, Docker's status line, published ports and Compose project."""
    labels = {SCOPE["label"]: SCOPE["value"], **({COMPOSE: stack} if stack else {})}
    return {
        "id": hashlib.sha256(name.encode()).hexdigest(), "name": name, "image": image, "image_id": "sha256:" + "5e" * 32,
        "created": "2026-12-03T03:41:00Z", "state": state, "status": status, "labels": labels, "network_mode": "bridge",
        "ports": [{"private_port": private, "public_port": public, "type": "tcp"} for public, private in ports],
    }


# The approved Containers card: seven containers, four running, two Compose stacks.
DESIGN_CONTAINERS = (
    design("app-gateway", "caddy:2.9", "running", "Up 6 hours", [(8443, 443), (8443, 443)], "workspace"),
    design("cache", "valkey:8.1", "running", "Up 6 hours", [(None, 6379)], "workspace"),
    design("index-worker", "atlas-indexer:1.6", "restarting", "Restarting (1)", stack="workspace"),
    design("metrics", "otel-collector:0.145", "paused", "Paused 16 min ago", [(None, 4317)], "observability"),
    design("notes-db", "postgres:17", "running", "Up 6 hours", [(None, 5432)], "workspace"),
    design("object-store", "minio:2026.10", "exited", "Exited yesterday", [(9000, 9000)], "observability"),
    design("web-preview", "nginx:1.29", "created", "Created 2 hours ago", [(8080, 80)]),
)
DESIGN_LOGS = [
    "09:41:02 INFO Loaded configuration", "09:41:02 INFO Admin endpoint ready", "09:41:03 INFO Listening on :443",
    "09:44:15 INFO GET /healthz 200 1.2ms", "09:46:18 INFO GET /api/notes 200 14.6ms",
    "09:48:43 WARN Retrying upstream connection", "09:48:44 INFO Upstream ready",
]
DESIGN_INVENTORY = {
    "images": [{"name": name, "summary": size} for name, size in (
        ("atlas-indexer:1.6", "212 MB"), ("caddy:2.9", "48 MB"), ("minio:2026.10", "164 MB"), ("nginx:1.29", "72 MB"),
        ("otel-collector:0.145", "236 MB"), ("postgres:17", "438 MB"), ("valkey:8.1", "41 MB"), ("workspace/tools:1", "96 MB"))],
    "volumes": [{"name": name, "summary": "local"} for name in ("caddy-data", "minio-data", "notes-db", "otel-wal", "valkey-data")],
    "networks": [{"name": name, "summary": driver} for name, driver in (("bridge", "bridge"), ("observability_default", "bridge"),
                                                                         ("workspace_default", "bridge"))],
}
DESIGN_RECIPES = ({"name": "workspace/tools:1", "dockerfile": "FROM alpine:3.20\nRUN apk add --no-cache git"},
                  {"name": "atlas-indexer:1.6", "dockerfile": "FROM python:3.13-slim\nCOPY . /srv/atlas"})
ACTIONS = {
    "start": ("running", "Up Less than a second"),
    "stop": ("exited", "Exited (0) Less than a second ago"),
    "restart": ("running", "Up Less than a second"),
}


class ContainersAPI:
    def __init__(self, *, capable=False):
        self.capable = capable
        self.endpoint = LOCAL_DOCKER
        self.created = []
        self.rows = [dict(row) for row in DESIGN_CONTAINERS] if capable else [ROW]
        self.requests = []
        self.unexpected = []
        self.recipes = {}
        self.next_id = 1
        self.docker_reply = Event()
        self.docker_reply.set()
        self.offline = False
        self.empty = False
        self.refuse_next_recipe = False
        for recipe in DESIGN_RECIPES if capable else ():
            self.save(recipe)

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
        if self.capable and workspace:
            if method != "GET" and headers.get("X-Workspace-Request") != "1":
                return 403, {"error": "Send this change from the Containers workspace.", "code": "workspace-request"}
            return self.capable_reply(method, path, data)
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

    def capable_reply(self, method, path, data=None):
        """The fixture provider's answers for the card: inventory, logs and lifecycle as well as list and inspect."""
        if (method, path) == ("GET", "/api/docker"):
            return 200, {
                "status": "ok", "scope": SCOPE, "operations": CAPABLE_OPERATIONS,
                "docker": {"state": "reachable", "version": "29.9.1", "endpoint": self.endpoint},
                "inventory": {kind: len(items) for kind, items in DESIGN_INVENTORY.items()},
            }
        if (method, path) == ("GET", "/api/containers"):
            return 200, {"scope": SCOPE, "containers": self.rows}
        if (method, path) == ("PUT", "/api/docker/endpoint"):
            address = (data or {}).get("address", "")
            if address and not address.startswith(("unix:///", "tcp://", "ssh://")):
                return 400, {"error": "The address is not one Docker can be reached at.", "field": "address"}
            self.endpoint = address or LOCAL_DOCKER
            return 200, {"docker": {"state": "reachable", "endpoint": self.endpoint}}
        if (method, path) == ("POST", "/api/containers"):
            return self.create(data)
        if method == "GET" and path.removeprefix("/api/") in DESIGN_INVENTORY:
            kind = path.removeprefix("/api/")
            return 200, {kind: DESIGN_INVENTORY[kind]}
        parts = path.removeprefix("/api/containers/").split("/")
        row = next((row for row in self.rows if path.startswith("/api/containers/") and row["id"] == parts[0]), None)
        if row is not None and len(parts) == 1 and method == "GET":
            return 200, {"scope": SCOPE, "container": {
                **row, "running": row["state"] in ("running", "restarting"), "exit_code": 0, "restart_policy": "unless-stopped",
                "privileged": False, "read_only_rootfs": False, "cap_drop": ["NET_RAW"], "mounts": 1,
                "published_ports": len(row["ports"])}}
        if row is not None and parts[1:] == ["logs"] and method == "GET":
            return 200, {"lines": DESIGN_LOGS if row["name"] == "app-gateway" else []}
        if row is not None and len(parts) == 2 and parts[1] in ACTIONS and method == "POST":
            row["state"], row["status"] = ACTIONS[parts[1]]
            return 200, {"scope": SCOPE, "container": row}
        self.unexpected.append((method, path))
        return 404, {"error": "No such container in this scope."}

    def create(self, data):
        """Docker's answer to a new container: a name in use is its own refusal, in its own words."""
        self.created.append(data)
        name = data.get("name") or "eager_turing"
        if any(row["name"] == name for row in self.rows):
            return 409, {"error": f'Conflict. The container name "/{name}" is already in use. '
                                  "You have to remove (or rename) that container to be able to reuse that name."}
        taken = {port["public_port"] for row in self.rows if row["state"] == "running" for port in row["ports"] if port["public_port"]}
        for port in data.get("ports", []):
            if port.get("host_port") in taken:
                return 500, {"error": f"Bind for 0.0.0.0:{port['host_port']} failed: port is already allocated"}
        start = data.get("start", True)
        row = design(name, data["image"], "running" if start else "created",
                     "Up Less than a second" if start else "Created Less than a second ago",
                     [(port.get("host_port"), port["container_port"]) for port in data.get("ports", [])])
        row["labels"].update(data.get("labels", {}))
        self.rows.append(row)
        return 201, {"scope": SCOPE, "container": row}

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
