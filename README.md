# NeoCloud Containers

Create, read, list, edit and remove image recipes in the app’s own Postgres schema through NeoCloud SQL. Recipe names are unique across equivalent Docker tags. Removing a recipe does not touch any Docker image.

The host-dependent product flow requires a provider. The [requirements vault](requirements/index.md) and [approved design and implementation scope](requirements/designs/003-neocloud-migration.md) describe the available behavior and the remaining host dependency.

## Develop

```sh
npm ci
npm run build
npm run check
python3 -I scripts/check_links.py requirements
python3 -m unittest discover -s tests
python3 scripts/package_release.py v0.1.0-dev dist
```

Deploy the packaged app to a scratch node with only the modules declared in the manifest. Use the trailing-slash app URL so its assets and requests resolve under its mount point.

[NeoCloud app packaging and grants](https://github.com/flying-dice/neoc/blob/ff2d67937474ae9700c2d4281f2576a8644ac9a5/crates/neocloud/README.md)
