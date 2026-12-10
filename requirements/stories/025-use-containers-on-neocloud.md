---
type: story
importance: "Must have"
status: "VERIFIED"
---

# Use Containers on a NeoCloud node

As a NeoCloud user, I want to inspect the operator-approved Docker scope and manage my image recipes from a responsive Containers window.

## Acceptance criteria

- At 900 CSS pixels or wider, navigation, inventory and inspector appear side by side. Below 900, navigation opens from a button. Below 700, inspection opens in its own view with a back button. Controls are keyboard accessible and readable in light and dark mode.
- The workspace probes and lists the Docker scope on opening, without a code or lock action. A missing or inaccessible provider reports Docker unavailable and offers Refresh.
- Recipe writes require the same-origin browser request header. The compatibility Docker API retains its bearer and workspace Docker routes remain read-only.
- The scoped list shows names, images and state. Searching filters names and images case-insensitively. Selecting a listed container loads the provider's redacted inspection. Refresh obtains current data. Failure, inaccessible provider and empty scope are distinguishable.
- Images, Volumes, Networks, logs and host operations explain their availability. The app exposes no host mutation or arbitrary container lookup. Compose grouping depends on labels the qualified provider does not supply.
- Recipes can be listed, created, edited and removed. Saving failures keep the draft and explain the error. Closing a changed form asks before discarding. Removal asks once and leaves Docker images intact.
- The app functions from the launcher mount with or without a trailing slash. Both source and Linux sealed release archives contain the Fleet assets, and the sealed archive uses the verified Hyper version required by the node.

## Verification

The Fleet implementation passed all eight packaged browser checks in Chromium and WebKit against the Linux sealed release, including provider refusal, responsive navigation, recipe conflicts and draft recovery. The Linux packager tests passed, and the sealed release rebuilt byte-for-byte.

The Luau route check covers workspace-write rejection before SQL and the read-only Docker boundary.

## Related

- [Approved Containers design and NeoCloud scope](../designs/003-neocloud-migration.md)
- [Sidebar, list and inspector](../decisions/005-sidebar-list-inspector-that-collapses.md)
- [Image recipes](014-build-from-recipes.md)
