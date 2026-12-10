"""Exercise the packaged Containers frontend at NeoCloud's application mount."""

import argparse
from collections.abc import Callable
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

from fixture import (
    CODE, CONTAINER_ID, DUPLICATE, IMAGE, MOUNT, NAME, OFFLINE, RECIPE_REFUSAL, WRONG_CODE, ContainersAPI, serve,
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


def assert_private(page, *, locked):
    html = page.content()
    assert CODE not in html and WRONG_CODE not in html, "Access code leaked into HTML"
    assert page.evaluate("!localStorage.length && !sessionStorage.length"), "Unexpected browser storage"
    assert not page.context.cookies(), "Unexpected application cookies"
    if locked:
        assert NAME not in html and CONTAINER_ID not in html, "Locked Docker metadata remains in HTML"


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
        return workspace?.dataset.sidebar !== undefined && !workspace.inert;
    }""")


def open_app(page, url):
    page.goto(url)
    wait_for_app(page)


def submit_code(page, code, touch=False):
    access = page.get_by_test_id("access-code")
    expect(access).to_have_accessible_name("Docker access code")
    expect(access).to_have_attribute("type", "password")
    access.fill(code)
    activate(button(page, "Unlock Docker"), touch)


def inspect(page, touch=False):
    activate(row(page), touch)
    expect(page.get_by_test_id("container-details")).to_contain_text(re.compile("Restart policy", re.I))
    expect(page.get_by_text(IMAGE, exact=True).last).to_be_visible()
    activate(page.get_by_test_id("inspect-logs"), touch)
    expect(page.get_by_test_id("logs-unavailable")).to_contain_text(UNAVAILABLE)
    expect(page.get_by_test_id("logs-unavailable")).to_be_visible()
    activate(page.get_by_test_id("inspect-details"), touch)


def inventory_access(page, url, api):
    open_app(page, url)
    assert_private(page, locked=True)
    expect(row(page)).to_have_count(0)
    submit_code(page, WRONG_CODE)
    expect(page.get_by_test_id("unlock-error")).to_have_text("Enter the application access code.")
    expect(row(page)).to_have_count(0)
    submit_code(page, CODE)
    expect(row(page)).to_be_visible()
    expect(row(page)).to_contain_text("Running", ignore_case=True)
    expect(row(page)).to_contain_text(IMAGE)
    expect(row(page)).to_have_accessible_name(re.compile(f"{NAME}.*{re.escape(IMAGE)}.*running", re.I))
    inspect(page)
    assert ("GET", "/api/containers", True, True) in api.requests
    assert ("GET", f"/api/containers/{CONTAINER_ID}", True, True) in api.requests
    assert_private(page, locked=False)
    activate(button(page, "Lock Docker"), False)
    expect(page.get_by_label("Docker access code")).to_have_value("")
    assert_private(page, locked=True)

    submit_code(page, CODE)
    expect(row(page)).to_be_visible()
    before = len(api.requests)
    page.reload()
    wait_for_app(page)
    expect(page.get_by_label("Docker access code")).to_be_visible()
    assert_private(page, locked=True)
    assert all(not sent for _, _, _, sent in api.requests[before:])
    submit_code(page, CODE)
    expect(row(page)).to_be_visible()
    api.code_revoked = True
    activate(button(page, "Refresh"), False)
    expect(page.get_by_test_id("access-code")).to_be_visible()
    assert_private(page, locked=True)
    assert all(method == "GET" for method, *_ in api.requests)


def docker_refusal(page, url, api):
    api.docker_reply.clear()
    api.offline = True
    open_app(page, url + "/")
    try:
        submit_code(page, CODE)
        progress = page.get_by_test_id("unlock-status")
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
    if recovery.first.is_visible():
        activate(recovery.first, False)
    else:
        submit_code(page, CODE)


def navigate(page, name, touch=False):
    target = button(page, name)
    if not target.is_visible():
        activate(page.get_by_test_id("sidebar-toggle"), touch)
    activate(target, touch)


def browse(page, url, api, *, touch, wide):
    open_app(page, url + "/")
    submit_code(page, CODE, touch)
    expect(row(page)).to_be_visible()
    search = page.get_by_label("Find a container")
    search.fill("filter-that-matches-nothing")
    expect(row(page)).to_have_count(0)
    search.fill("LONGSEGMENT")
    expect(row(page)).to_be_visible()
    inspect(page, touch)
    assert api.requests[-1] == ("GET", f"/api/containers/{CONTAINER_ID}", True, True)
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
    assert_private(page, locked=False)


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


def run_case(browser, public, width, height, theme, touch, check: Callable):
    api = ContainersAPI()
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
    fingerprints = (CODE, WRONG_CODE, NAME, CONTAINER_ID)
    for asset in args.public_dir.rglob("*"):
        if asset.is_file():
            data = asset.read_bytes()
            assert not any(marker.encode() in data for marker in fingerprints), f"Fixture data found in {asset.name}"
    cases = [
        ("slashless-access-and-lock", 1032, 800, "light", False, inventory_access),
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
