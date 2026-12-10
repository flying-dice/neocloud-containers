# Containers browser acceptance

The suite serves the extracted release's public files at NeoCloud's app mount and
exercises them in Chromium and WebKit. The loopback API fixture follows the
qualified scoped provider's health, list and inspect responses. It also serves
recipe data and the API's duplicate-name response so the browser's draft and
error behavior can be verified. The Docker-backed node acceptance uses the real
provider and Postgres independently.

Build and extract the release before starting the browser check.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
scratch="$(mktemp -d)"
archive="$(python3 scripts/package_release.py v0.0.0-ci "$scratch")"
tar -xzf "$archive" -C "$scratch"
python3 -m venv "$scratch/venv"
"$scratch/venv/bin/python" -m pip install -r tests/browser/requirements.txt
"$scratch/venv/bin/python" -m playwright install chromium webkit
"$scratch/venv/bin/python" tests/browser/check_containers.py --browser chromium --public-dir "$scratch/public"
"$scratch/venv/bin/python" tests/browser/check_containers.py --browser webkit --public-dir "$scratch/public"
```

The same command accepts the public directory extracted from the sealed release.
