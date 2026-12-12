# NeoCloud Containers

Containers shows the Docker containers in an operator-approved label scope and displays the details returned by the scoped provider. The window reads the scope again every five seconds, and **Refresh** retries when Docker is unavailable. The iPad layout keeps navigation, inventory and inspector in view. Narrow screens have a sidebar button and a back button from the inspector.

Use **Recipes** to create, edit and remove an image name and Dockerfile from the app’s own Postgres schema. Recipe names are unique across equivalent Docker tags. Removing a recipe keeps any images built from it. Recipes are available independently of Docker. Recipe writes require the `X-Workspace-Request: 1` header used by the browser workspace. The qualified Docker provider supports inventory and redacted inspection. Logs, lifecycle controls, Compose grouping, image builds, and image, volume and network inventory are unavailable.

[Requirements vault](requirements/index.md) · [Design and qualified scope](requirements/designs/003-neocloud-migration.md)

## Develop

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
python3 -I scripts/check_links.py requirements
python3 -m unittest discover -s tests
python3 tests/check_route_access.py
python3 scripts/package_release.py v0.1.0-dev dist
```

The window is a Svelte 5 app (`src/`) on the Fleet UI Kit pinned in `package.json`; `npm run build` writes the release files to `app/public/`, which is not committed. `npm run dev` serves it with Vite; set `CONTAINERS_API_ORIGIN` to an installed node to proxy `/api`.

The launcher opens Containers at `/apps/containers/`. The Docker flow requires a sealed Linux x64 archive, the [qualified Docker provider](https://github.com/flying-dice/neoc/tree/59d90b8590585032c5b8b83df2588ae8779c21ae/spec/neocloud/a7-containers-provider), and an operator grant for the bundled native module `hyper`. The source package can be used for recipes without native support.

Run the sealed build on Linux with the published NeoC `v0.4.0-alpha.2` CLI and the [Hyper v0.1.0 Linux x64 release archive](https://github.com/flying-dice/neoc-vnd-hyper/releases/tag/v0.1.0). The build validates the pinned Hyper digest and ABI before extracting the library.

```sh
python3 scripts/package_sealed.py v0.1.0-dev dist \
  --neoc /path/to/neoc \
  --hyper /path/to/neoc-hyper-0.1.0-x86_64-unknown-linux-gnu.tar.gz
```

The node operator retains the SQL and launcher grants, allows the sealed app's `hyper` module, and configures `CONTAINERS_PROVIDER_URL` with the fixed loopback provider origin, `CONTAINERS_PROVIDER_TOKEN` with its credential, and `CONTAINERS_ACCESS_SHA256` with the SHA-256 digest of the separate 64-character hexadecimal bearer given to authorized API clients. The Docker provider enforces the label scope and verifies membership on inspection.
