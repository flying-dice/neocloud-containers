---
type: design
---

# Containers NeoCloud migration

![Approved Containers design on iPhone and iPad](images/approved-os27.png)

The [approved OS 27 design packet](https://github.com/flying-dice/neocloud-apps/blob/bfb6c0c06ed44d9dfe0c6b226ed6769508f802b2/design/2026-12-03-migration-review/README.md) established the sidebar, inventory and inspector layout. [Product owner approval](https://flying-dice.atlassian.net/browse/NEOC-580)

## Qualified NeoCloud release

The window uses Fleet UIKit, with the inventory and inspector side by side on iPad and stacked on narrow screens. Recipes are reachable from the sidebar and use an editor with field errors and discard confirmation.

Docker discovery and inspection use the alpha-qualified provider, with its fixed operator-configured endpoint and Docker label scope. The inventory displays name, image and state. Details display the provider's redacted data, including network mode, restart policy and counts for mounts and published ports. The provider omits Compose labels, raw ports, environment values and command details. Logs, image inventory, builds, networks, volumes and host changes remain unavailable. The app explains the limits and offers Refresh when the configured provider is unreachable.

The workspace reads the same redacted Docker scope directly. Recipe changes require a header that cross-origin pages cannot send without CORS permission. The bearer-protected Docker API remains available to existing clients. Recipes continue to use the app's own Postgres schema through NeoCloud SQL and respect existing app grants. Removing a recipe leaves Docker images intact.

The window is built as a Svelte app on the shared Fleet UI Kit. Following the [portfolio decisions of 12 December 2026](https://github.com/flying-dice/neocloud-apps/blob/main/design/2026-12-12-portfolio-decisions.md), the approved card's Compose stacks, Images, Volumes and Networks counts and lists, row switches, Stop, Start and Restart, the live Logs card, New Container with its form and checks (stories 007 and 011) and Choose Another Docker… (story 018) are built against a fixture provider that reports those `operations` (`logs`, `start`, `stop`, `restart`, `create`, `connect`, `images`, `volumes`, `networks`), Compose project labels, Docker's status line and published ports. The qualified provider reports `list` and `inspect` only, so the release keeps the read-only note, the Logs explanation, the unavailable Images, Volumes and Networks views and the operator-configured Docker with its scope, without New Container or the chooser. The live wiring is tracked in [NEOC-615](https://flying-dice.atlassian.net/browse/NEOC-615).

### Design note: "This Node" for the local Docker

The approved card's sidebar foot reads "Docker on This Mac", and so does the phone list's header beside All Containers. [Story 018](../stories/018-choose-another-docker.md) gives the same wording: it names the Docker in use and treats an empty address as the local Docker. On NeoCloud that local Docker runs on the node, not on a Mac. The window therefore says "Docker on This Node" at the sidebar foot and "This Node" in the phone header and in the Choose Another Docker… address field.

The product owner ruled on 13 December 2026 that a story's rule beats the card's sample content, and that Containers says "This Node" rather than "This Mac" ([portfolio decisions, "Product owner rulings, 13 December 2026"](https://github.com/flying-dice/neocloud-apps/blob/main/design/2026-12-12-portfolio-decisions.md)). The placement, type and glyph follow the card unchanged. A remote Docker still shows its host name.

## Installed app

The installed iPad window shows the scoped inventory and inspector together. On iPhone the inspector opens above the inventory. Both views show Docker data from containers started for the review.

| Device | Light | Dark |
| --- | --- | --- |
| iPad | [Light window](images/containers-fleet-ipad-light.png) | [Dark window](images/containers-fleet-ipad-dark.png) |
| iPhone | [Light window](images/containers-fleet-iphone-light.png) | [Dark window](images/containers-fleet-iphone-dark.png) |

## Related

- [Product requirements](../index.md)
- [Qualified release acceptance criteria](../stories/025-use-containers-on-neocloud.md)
- [Image recipes](../stories/014-build-from-recipes.md)
