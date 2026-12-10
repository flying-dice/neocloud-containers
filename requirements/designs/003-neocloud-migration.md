---
type: design
---

# Containers NeoCloud migration

![Approved Containers design on iPhone and iPad](images/approved-os27.png)

The [approved OS 27 design packet](https://github.com/flying-dice/neocloud-apps/blob/bfb6c0c06ed44d9dfe0c6b226ed6769508f802b2/design/2026-12-03-migration-review/README.md) established the sidebar, inventory and inspector layout. [Product owner approval](https://flying-dice.atlassian.net/browse/NEOC-580)

## Qualified NeoCloud release

The window uses Fleet UIKit, with the inventory and inspector side by side on iPad and stacked on narrow screens. Recipes are reachable from the sidebar and use an editor with field errors and discard confirmation.

Docker discovery and inspection use the alpha-qualified provider, with its fixed operator-configured endpoint and Docker label scope. The inventory displays name, image and state. Details display the provider's redacted data, including network mode, restart policy and counts for mounts and published ports. The provider omits Compose labels, raw ports, environment values and command details. Logs, image inventory, builds, networks, volumes and host changes remain unavailable. The app explains the limits and offers Refresh when the configured provider is unreachable.

An operator-provided code unlocks Docker in the browser. Lock clears the code and Docker results. Recipes continue to use the app's own Postgres schema through NeoCloud SQL and respect existing app grants. Removing a recipe leaves Docker images intact.

## Related

- [Product requirements](../index.md)
- [Qualified release acceptance criteria](../stories/025-use-containers-on-neocloud.md)
- [Image recipes](../stories/014-build-from-recipes.md)
