"""Exercise the packaged Containers frontend at NeoCloud's application mount."""

import argparse
from collections.abc import Callable
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

from fixture import (
    CODE, CONTAINER_ID, DESIGN_CONTAINERS, DUPLICATE, IMAGE, MOUNT, NAME, OFFLINE, RECIPE_REFUSAL, WRONG_CODE, ContainersAPI, serve,
)


DRAFT = "FROM alpine:3.20\nRUN printf 'browser acceptance'"
UPDATED = f"{DRAFT}\nLABEL purpose=test"
LOADING = re.compile(r"loading|checking|connecting|unlocking", re.I)
UNAVAILABLE = re.compile(r"unavailable|not supported|read.only", re.I)


def button(page, name):
    return page.get_by_role("button", name=name, exact=isinstance(name, str))


def row(page):
    return page.get_by_test_id("container-row").filter(has_text=NAME)


def activate(target, touch):
    expect(target).to_be_visible()
    if touch:
        bounds = target.bounding_box()
        assert bounds["height"] >= 44 and bounds["width"] >= 44, "Touch target is smaller than 44×44"
        target.tap()
    else:
        target.focus()
        target.press("Enter")


def assert_private(page):
    html = page.content()
    assert CODE not in html and WRONG_CODE not in html, "Access code leaked into HTML"
    assert page.evaluate("!localStorage.length && !sessionStorage.length"), "Unexpected browser storage"
    assert not page.context.cookies(), "Unexpected application cookies"


def assert_no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert page.evaluate("visualViewport.scale === 1")
    assert page.evaluate("""() => [...document.querySelectorAll('main, aside, nav')].every(
        element => !element.clientWidth || element.scrollWidth <= element.clientWidth + 1)""")
    viewport = page.locator("meta[name=viewport]").get_attribute("content")
    assert not re.search(r"user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\D|$)", viewport, re.I)


def wait_for_app(page):
    # The runtime imports Fleet and then attaches the app's event handlers.
    page.wait_for_function("""() => {
        const workspace = document.querySelector("#workspace");
        return workspace && !workspace.inert;
    }""")


def open_app(page, url):
    page.goto(url)
    wait_for_app(page)


def choose_view(page, name, touch):
    """Logs and Details are the Kit's segmented control: its tabs are drawn 26 high, as on the card, and 44 or more wide."""
    tab = page.get_by_test_id("inspector-views").get_by_role("tab", name=name)
    expect(tab).to_be_visible()
    if touch:
        bounds = tab.bounding_box()
        assert bounds["height"] >= 24 and bounds["width"] >= 44, "Segment is smaller than 44×24"
        tab.tap()
    else:
        tab.focus()
        tab.press("Enter")
    expect(tab).to_have_attribute("aria-selected", "true")


def inspect(page, touch=False):
    activate(row(page), touch)
    expect(page.get_by_test_id("container-details")).to_contain_text(re.compile("Restart policy", re.I))
    expect(page.get_by_text(IMAGE, exact=True).last).to_be_visible()
    expect(page.get_by_test_id("read-only-note")).to_contain_text(UNAVAILABLE)
    choose_view(page, "Logs", touch)
    expect(page.get_by_test_id("logs-unavailable")).to_contain_text(UNAVAILABLE)
    expect(page.get_by_test_id("logs-unavailable")).to_be_visible()
    choose_view(page, "Details", touch)


def inventory_access(page, url, api):
    open_app(page, url)
    expect(row(page)).to_be_visible()
    expect(page.get_by_test_id("access-code")).to_have_count(0)
    # The qualified provider neither creates containers nor changes Docker: the operator-configured state.
    expect(page.get_by_test_id("new-container")).to_have_count(0)
    expect(page.get_by_test_id("choose-docker")).to_have_count(0)
    expect(page.get_by_test_id("docker")).to_contain_text("Scoped to browser")
    expect(button(page, "Lock Docker")).to_have_count(0)
    expect(row(page)).to_contain_text("Running", ignore_case=True)
    expect(row(page)).to_contain_text(IMAGE)
    expect(row(page)).to_have_accessible_name(re.compile(f"{NAME}.*{re.escape(IMAGE)}.*running", re.I))
    inspect(page)
    assert ("GET", "/api/workspace/containers", False, False) in api.requests
    assert ("GET", f"/api/workspace/containers/{CONTAINER_ID}", False, False) in api.requests
    assert_private(page)
    page.reload()
    expect(row(page)).to_be_visible()
    assert all(not sent for _, _, _, sent in api.requests)


def docker_refusal(page, url, api):
    api.docker_reply.clear()
    api.offline = True
    open_app(page, url + "/")
    try:
        progress = page.get_by_test_id("docker-status")
        expect(progress).to_be_visible()
        expect(progress).to_have_text(LOADING)
        expect(row(page)).to_have_count(0)
    finally:
        api.docker_reply.set()
    expect(page.get_by_test_id("docker-status")).to_contain_text(OFFLINE)
    expect(page.get_by_test_id("docker-status")).to_be_visible()
    expect(row(page)).to_have_count(0)
    api.offline = False
    api.empty = True
    retry(page)
    expect(page.get_by_text(re.compile(r"no containers", re.I)).first).to_be_visible()
    api.empty = False
    retry(page)
    expect(row(page)).to_be_visible()


def retry(page):
    recovery = button(page, re.compile(r"^(retry|refresh)$", re.I))
    activate(recovery.first, False)


def navigate(page, name, touch=False):
    target = page.get_by_test_id("nav-" + name.lower())
    if not target.is_visible():
        activate(page.get_by_test_id("sidebar-toggle"), touch)
    activate(target, touch)


def browse(page, url, api, *, touch, wide):
    open_app(page, url + "/")
    expect(row(page)).to_be_visible()
    search = page.get_by_test_id("container-search").locator("input")
    search.fill("filter-that-matches-nothing")
    expect(row(page)).to_have_count(0)
    search.fill("LONGSEGMENT")
    expect(row(page)).to_be_visible()
    inspect(page, touch)
    # The window reads the scope live, so a poll may follow the inspection.
    assert ("GET", f"/api/workspace/containers/{CONTAINER_ID}", False, False) in api.requests
    assert_no_overflow(page)
    if wide:
        expect(row(page)).to_be_visible()
    else:
        expect(row(page)).not_to_be_visible()
        activate(page.get_by_test_id("back-to-containers"), touch)
        expect(row(page)).to_be_visible()
        expect(row(page)).to_be_focused()
    for section in ("Images", "Volumes", "Networks"):
        navigate(page, section, touch)
        unavailable = page.get_by_test_id("unavailable-copy")
        expect(unavailable).to_be_visible()
        expect(unavailable).to_contain_text(section)
        expect(unavailable).to_contain_text(UNAVAILABLE)
    navigate(page, "Recipes", touch)
    expect(button(page, "New recipe")).to_be_visible()
    assert_no_overflow(page)
    assert_private(page)


def open_recipes(page, url):
    open_app(page, url + "/")
    navigate(page, "Recipes")
    expect(button(page, "New recipe")).to_be_visible()


def add_recipe(page, name, dockerfile):
    activate(button(page, "New recipe"), False)
    expect(button(page, "Save recipe")).to_be_disabled()
    page.get_by_label("Image name", exact=True).fill(name)
    page.get_by_label("Dockerfile", exact=True).fill(dockerfile)
    activate(button(page, "Save recipe"), False)


def recipes_crud(page, url, api):
    open_recipes(page, url)
    add_recipe(page, "workspace/acceptance:latest", DRAFT)
    edit = button(page, "Edit workspace/acceptance:latest")
    activate(edit, False)
    dockerfile = page.get_by_label("Dockerfile", exact=True)
    expect(dockerfile).to_have_value(DRAFT)
    dockerfile.fill(UPDATED)
    activate(button(page, "Save recipe"), False)
    expect(dockerfile).not_to_be_visible()
    open_recipes(page, url)
    activate(edit, False)
    expect(dockerfile).to_have_value(UPDATED)
    remove = button(page, "Remove recipe")
    activate(remove, False)
    confirmation = page.get_by_test_id("confirmation")
    expect(confirmation).to_contain_text(re.compile(r"keep.*images|images.*remain", re.I))
    expect(confirmation).to_be_visible()
    activate(button(confirmation, "Cancel"), False)
    assert len(api.recipes) == 1
    activate(remove, False)
    activate(button(confirmation, re.compile(r"^remove", re.I)), False)
    expect(edit).to_have_count(0)
    assert not api.recipes


def canonical_conflict(page, url, api):
    open_recipes(page, url)
    add_recipe(page, "alpine", DRAFT)
    expect(button(page, "Edit alpine")).to_be_visible()
    alias = "docker.io/library/alpine:latest"
    add_recipe(page, alias, UPDATED)
    expect(page.get_by_test_id("recipe-name-error")).to_have_text(DUPLICATE)
    name = page.get_by_label("Image name", exact=True)
    dockerfile = page.get_by_label("Dockerfile", exact=True)
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(name).to_have_value(alias)
    expect(dockerfile).to_have_value(UPDATED)
    activate(button(page, "Cancel"), False)
    activate(button(page, "Keep editing"), False)
    expect(dockerfile).to_have_value(UPDATED)
    assert len(api.recipes) == 1
    name.fill("workspace/distinct:latest")
    activate(button(page, "Save recipe"), False)
    expect(button(page, "Edit workspace/distinct:latest")).to_be_visible()
    assert len(api.recipes) == 2

    activate(button(page, "Edit workspace/distinct:latest"), False)
    name.fill(alias)
    activate(button(page, "Save recipe"), False)
    expect(page.get_by_test_id("recipe-name-error")).to_have_text(DUPLICATE)
    expect(name).to_have_value(alias)
    expect(dockerfile).to_have_value(UPDATED)
    assert {record["name"] for record in api.recipes.values()} == {"alpine", "workspace/distinct:latest"}


def recipe_write_refusal(page, url, api):
    open_recipes(page, url)
    api.refuse_next_recipe = True
    add_recipe(page, "workspace/retry:latest", DRAFT)
    expect(page.get_by_test_id("recipe-error")).to_have_text(RECIPE_REFUSAL)
    expect(page.get_by_test_id("recipe-name")).to_have_value("workspace/retry:latest")
    expect(page.get_by_test_id("recipe-dockerfile")).to_have_value(DRAFT)
    activate(button(page, "Cancel"), False)
    activate(button(page, "Discard draft"), False)
    expect(page.get_by_test_id("recipe-editor")).not_to_be_visible()
    assert not api.recipes


def card_fixture(page, url, api):
    """Provider-blocked states (NEOC-615) built against the fixture provider serving the approved card's data."""
    open_app(page, url + "/")
    expect(page.get_by_test_id("docker-status")).to_have_text("7 containers · 4 running")
    for testid, count in (("nav-containers", "7"), ("nav-stack-observability", "2"), ("nav-stack-workspace", "4"),
                          ("nav-images", "8"), ("nav-volumes", "5"), ("nav-networks", "3"), ("nav-recipes", "2")):
        expect(page.get_by_test_id(testid)).to_contain_text(count)
    expect(page.get_by_test_id("sidebar")).to_contain_text("Compose Stacks")
    gateway = page.get_by_test_id("container-row").filter(has_text="app-gateway")
    expect(gateway).to_contain_text("Up 6 hours · 8443 → 443/tcp")
    activate(gateway, False)
    expect(page.get_by_test_id("inspector-views").get_by_role("tab", name="Logs")).to_have_attribute("aria-selected", "true")
    logs = page.get_by_test_id("logs")
    expect(logs).to_contain_text("09:48:43 WARN Retrying upstream connection")
    expect(page.get_by_test_id("logs-live")).to_be_visible()
    expect(page.get_by_test_id("detail-stack")).to_have_text("Workspace")
    expect(page.get_by_test_id("read-only-note")).to_have_count(0)
    warn = logs.get_by_text("WARN", exact=True)
    assert warn.evaluate("element => getComputedStyle(element).color") != logs.evaluate("element => getComputedStyle(element).color")
    stop = page.get_by_test_id("action-toggle")
    expect(stop).to_have_text("Stop")
    activate(stop, False)
    expect(page.get_by_test_id("detail-state")).to_contain_text("Stopped")
    expect(stop).to_have_text("Start")
    expect(page.get_by_test_id("action-restart")).to_be_disabled()
    expect(page.get_by_test_id("logs-live")).to_have_count(0)
    expect(page.get_by_test_id("docker-status")).to_have_text("7 containers · 3 running")
    activate(stop, False)
    expect(page.get_by_test_id("detail-state")).to_contain_text("Running")
    activate(page.get_by_test_id("action-restart"), False)
    expect(gateway).to_contain_text("Up Less than a second")
    metrics = page.get_by_test_id("container-row").filter(has_text="metrics")
    switch = page.locator("li", has=metrics).get_by_test_id("row-switch")
    expect(switch).to_have_attribute("aria-checked", "false")
    switch.click()
    expect(metrics).to_contain_text("Running")
    expect(switch).to_have_attribute("aria-checked", "true")
    activate(page.get_by_test_id("nav-stack-observability"), False)
    expect(page.get_by_test_id("container-row")).to_have_count(2)
    expect(page.get_by_test_id("section-label")).to_have_text("Observability")
    activate(page.get_by_test_id("nav-images"), False)
    expect(page.get_by_test_id("resource-list").locator("li")).to_have_count(8)
    expect(page.get_by_test_id("resource-list")).to_contain_text("caddy:2.9")
    activate(page.get_by_test_id("nav-recipes"), False)
    expect(page.get_by_test_id("recipe-row")).to_have_count(2)
    gateway_id = next(row["id"] for row in DESIGN_CONTAINERS if row["name"] == "app-gateway")
    metrics_id = next(row["id"] for row in DESIGN_CONTAINERS if row["name"] == "metrics")
    changes = [(method, path) for method, path, _, _ in api.requests if method != "GET"]
    assert changes == [("POST", f"/api/workspace/containers/{gateway_id}/stop"), ("POST", f"/api/workspace/containers/{gateway_id}/start"),
                       ("POST", f"/api/workspace/containers/{gateway_id}/restart"), ("POST", f"/api/workspace/containers/{metrics_id}/start")], changes


def field(page, testid):
    return page.get_by_test_id(testid).locator("input")


def create_container(page, url, api):
    """New Container (stories 007, 011) against the fixture provider: field checks, a Docker refusal, then the new row."""
    open_app(page, url + "/")
    expect(page.get_by_test_id("docker-status")).to_have_text("7 containers · 4 running")
    activate(page.get_by_test_id("new-container"), False)
    sheet = page.get_by_test_id("create-sheet")
    expect(sheet).to_be_visible()
    submit = page.get_by_test_id("create-submit")
    expect(submit).to_be_disabled()
    expect(page.get_by_test_id("create-error-image")).to_have_count(0)
    field(page, "create-image").fill("Nginx 1.27")
    expect(page.get_by_test_id("create-error-image")).to_contain_text("isn’t an image name Docker accepts")
    expect(submit).to_be_disabled()
    field(page, "create-image").fill("nginx:1.29")
    field(page, "create-name").fill("app-gateway")
    expect(page.get_by_test_id("create-error-name")).to_contain_text("“app-gateway” already exists")
    field(page, "create-name").fill("w")
    expect(page.get_by_test_id("create-error-name")).to_contain_text("at least 2 characters")
    field(page, "create-name").fill("web")
    field(page, "create-command").fill("sh -c 'echo hi")
    expect(page.get_by_test_id("create-error-command")).to_have_text("The command has an opening quote with no closing quote.")
    expect(submit).to_be_disabled()
    field(page, "create-command").fill("nginx -g 'daemon off;'")
    page.get_by_test_id("create-add-env").click()
    field(page, "create-env-0-name").fill("NGINX_HOST")
    field(page, "create-env-0-value").fill("example.test")
    expect(field(page, "create-env-0-value")).to_have_attribute("type", "password")
    page.get_by_test_id("create-show-values").click()
    expect(field(page, "create-env-0-value")).to_have_attribute("type", "text")
    page.get_by_test_id("create-add-ports").click()
    page.get_by_test_id("create-add-ports").click()
    field(page, "create-ports-0-host").fill("8443")
    field(page, "create-ports-0-container").fill("80")
    field(page, "create-ports-1-host").fill("8443")
    field(page, "create-ports-1-container").fill("81")
    expect(page.get_by_test_id("create-error-ports")).to_have_text("Port 2 of 2: host port 8443/tcp is already used by port 1.")
    page.get_by_role("button", name="Remove port 2").click()
    page.get_by_test_id("create-add-labels").click()
    expect(submit).to_be_enabled()
    submit.click()
    banner = page.get_by_test_id("create-banner")
    expect(banner).to_have_text("Couldn’t create “web”: Bind for 0.0.0.0:8443 failed: port is already allocated")
    expect(field(page, "create-name")).to_have_value("web")
    field(page, "create-ports-0-host").fill("8081")
    submit.click()
    expect(sheet).to_be_hidden()
    web = page.get_by_test_id("container-row").filter(has=page.locator(".ui-list-title").get_by_text("web", exact=True))
    expect(web).to_contain_text("8081 → 80/tcp")
    expect(web).to_have_attribute("aria-current", "true")
    expect(page.get_by_test_id("inspector")).to_contain_text("nginx:1.29")
    expect(page.get_by_test_id("docker-status")).to_have_text("8 containers · 5 running")
    assert api.created[-1] == {
        "image": "nginx:1.29", "name": "web", "command": ["nginx", "-g", "daemon off;"], "env": ["NGINX_HOST=example.test"],
        "ports": [{"host_port": 8081, "container_port": 80, "protocol": "tcp"}], "publish_all": False, "mounts": [],
        "network": "bridge", "restart_policy": {"name": "no"}, "labels": {}, "start": True,
    }, api.created[-1]
    assert len(api.created) == 2


def create_on_phone(page, url, api):
    """On a phone the card puts New Container in the title bar; an untouched form closes without asking."""
    open_app(page, url + "/")
    expect(page.get_by_test_id("docker-place")).to_contain_text("This Node")
    activate(page.get_by_test_id("new-container"), True)
    expect(page.get_by_test_id("create-sheet")).to_be_visible()
    assert page.evaluate("document.getElementById('create').scrollWidth <= document.getElementById('create').clientWidth")
    activate(page.get_by_test_id("create-cancel"), True)
    expect(page.get_by_test_id("create-sheet")).to_be_hidden()
    expect(page.get_by_test_id("new-container")).to_be_focused()
    assert not api.created


def choose_docker(page, url, api):
    """Choose Another Docker (story 018) against the fixture provider, which keeps the chosen address."""
    open_app(page, url + "/")
    in_use = page.get_by_test_id("docker-in-use")
    expect(in_use).to_have_text("Docker on This Node")
    choose = page.get_by_test_id("choose-docker")
    expect(choose).to_have_text("Choose Another Docker…")
    activate(choose, False)
    address = field(page, "docker-address")
    address.fill("http://build-host.example.test")
    expect(page.get_by_test_id("docker-address-error")).to_have_text("The address is not one Docker can be reached at.")
    expect(page.get_by_test_id("connect-submit")).to_be_disabled()
    address.fill("tcp://build-host.example.test:2376")
    expect(page.get_by_test_id("docker-address-error")).to_have_count(0)
    page.get_by_test_id("connect-submit").click()
    expect(page.get_by_test_id("connect-sheet")).to_be_hidden()
    expect(in_use).to_have_text("Docker on build-host.example.test")
    assert api.endpoint == "tcp://build-host.example.test:2376"
    activate(choose, False)
    expect(address).to_have_value("tcp://build-host.example.test:2376")
    address.fill("")
    address.press("Enter")
    expect(in_use).to_have_text("Docker on This Node")


def run_case(browser, public, width, height, theme, touch, check: Callable):
    api = ContainersAPI(capable=check in (card_fixture, create_container, create_on_phone, choose_docker))
    context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=theme, has_touch=touch)
    context.set_default_timeout(4000)
    page = context.new_page()
    errors, bad_assets, foreign = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda response: bad_assets.append(response.url)
            if response.status >= 400 and "/api/" not in response.url else None)
    try:
        with serve(public, api) as url:
            origin = url.removesuffix(MOUNT)

            def same_origin(route):
                if route.request.url.startswith(origin + "/"):
                    route.continue_()
                else:
                    foreign.append("cross-origin request")
                    route.abort()

            def no_websocket(socket):
                foreign.append("websocket")
                socket.close()

            context.route("**/*", same_origin)
            context.route_web_socket("**/*", no_websocket)
            check(page, url, api)
        assert not (api.unexpected or errors or bad_assets or foreign), (api.unexpected, errors, bad_assets, foreign)
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=("chromium", "webkit"), required=True)
    parser.add_argument("--public-dir", type=Path, required=True)
    parser.add_argument("--executable", type=Path)
    args = parser.parse_args()
    for relative in ("index.html", "notices.txt"):
        if not (args.public_dir / relative).is_file():
            parser.error(f"the extracted public directory is missing {relative}")
    for pattern in ("assets/*.js", "assets/*.css"):
        if len(list(args.public_dir.glob(pattern))) != 1:
            parser.error(f"the extracted public directory needs one {pattern}")
    fingerprints = (CODE, WRONG_CODE, NAME, CONTAINER_ID)
    for asset in args.public_dir.rglob("*"):
        if asset.is_file():
            data = asset.read_bytes()
            assert not any(marker.encode() in data for marker in fingerprints), f"Fixture data found in {asset.name}"
    cases = [
        ("slashless-direct-inventory", 1032, 800, "light", False, inventory_access),
        ("card-fixture-provider", 1032, 1376, "light", False, card_fixture),
        ("card-fixture-create-container", 1032, 1376, "light", False, create_container),
        ("card-fixture-create-on-phone", 393, 852, "dark", True, create_on_phone),
        ("card-fixture-choose-docker", 1032, 1376, "dark", False, choose_docker),
        ("loading-refusal-recovery", 1032, 800, "dark", False, docker_refusal),
        ("recipe-crud", 1032, 800, "light", False, recipes_crud),
        ("recipe-write-refusal-and-discard", 1032, 800, "light", False, recipe_write_refusal),
        ("canonical-recipe-conflict-and-draft", 820, 1000, "dark", False, canonical_conflict),
        ("wide-keyboard-light", 1032, 1376, "light", False,
         lambda page, url, api: browse(page, url, api, touch=False, wide=True)),
        ("medium-touch-light", 820, 1180, "light", True,
         lambda page, url, api: browse(page, url, api, touch=True, wide=True)),
        ("minimum-touch-dark", 360, 420, "dark", True,
         lambda page, url, api: browse(page, url, api, touch=True, wide=False)),
    ]
    failures = []
    with sync_playwright() as playwright:
        browser = getattr(playwright, args.browser).launch(executable_path=args.executable)
        try:
            for label, *case in cases:
                try:
                    run_case(browser, args.public_dir, *case)
                    print(f"PASS {label}", flush=True)
                except Exception as failure:
                    failures.append(f"{label}: {failure}")
        finally:
            browser.close()
    if failures:
        raise AssertionError("\n\n".join(failures))


if __name__ == "__main__":
    main()
