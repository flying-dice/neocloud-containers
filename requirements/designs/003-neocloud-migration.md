---
type: design
---

# Containers NeoCloud migration

![Approved Containers design on iPhone and iPad](images/approved-os27.png)

This is the Containers comparison from the [approved OS 27 design packet](https://github.com/flying-dice/neocloud-apps/blob/bfb6c0c06ed44d9dfe0c6b226ed6769508f802b2/design/2026-12-03-migration-review/README.md). [Product owner approval](https://flying-dice.atlassian.net/browse/NEOC-580)

## Image recipe management

Create, read, list, edit and remove image recipes in the app’s own Postgres schema through NeoCloud SQL. Recipe names are unique across equivalent Docker tags. Removing a recipe does not touch any Docker image.

GET /api/docker and POST /api/recipes/{id}/build return 503. GET and POST /api/recipes and GET, PUT and DELETE /api/recipes/{id} implement the recipe path.

## Host dependency

The local NeoCloud node at port 8080 reported no native modules in GET /api/platform and no configured adapters in GET /api/adapters. NeoCloud restricts host capabilities to operator-installed and granted native modules. The current Luau adapter port is for telemetry. [NeoCloud runtime and native modules](https://github.com/flying-dice/neoc/blob/ff2d67937474ae9700c2d4281f2576a8644ac9a5/crates/neocloud/README.md#native-modules)

**Missing functionality.** Container and Compose inventory, inspection, logs, live updates, mutations, image inventory, pulls, builds, pruning, volumes, networks, configured Docker endpoints, and the limited container agent operations.

**Provider requirements.** An operator-installed and granted Docker provider for inventory, logs and approved Docker mutations. It needs an explicitly bound Docker endpoint and narrow Docker operations. The application needs no raw socket, arbitrary outbound proxy or native module bundled with it.

The approved pictures show an operational host. Compare that state at matched iPhone and iPad viewports after the provider is available. The current browser state has separate recovery behavior.

## Framework7 implementation

Use Framework7 9.4.0 in its iOS theme. [Popup](https://framework7.io/docs/popup) and [Dialog](https://framework7.io/docs/dialog) handle the recipe editor and the destructive confirmation. [List View](https://framework7.io/docs/list-view) handles the recipe list. CSS is limited to the Dockerfile’s monospace field, wrapping long names and hidden helper text.

## Verification

A scratch NeoCloud deployment verified read, add, edit, delete, required fields, Docker tag aliases, conflicting edits and six simultaneous duplicate submissions creating one recipe. Browser checks exercised the form, retained a draft after refusal, saved an edit across reload and confirmed deletion at the iPhone viewport. The browser layout also loaded at the iPad viewport.

## Related

- [Product requirements](../index.md)
- [Applicable story](../stories/014-build-from-recipes.md)
