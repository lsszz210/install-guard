# Lockfile formats and the fields Install Guard reads

## package-lock.json / npm-shrinkwrap.json — lockfileVersion 2 and 3

```json
{
  "lockfileVersion": 3,
  "packages": {
    "": { "name": "app", "dependencies": { "lodash": "^4.17.21" } },
    "node_modules/lodash": {
      "version": "4.17.21",
      "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
      "integrity": "sha512-…",
      "hasInstallScript": false
    },
    "node_modules/@scope/pkg": { "version": "1.0.0", "resolved": "…", "integrity": "sha512-…" }
  }
}
```

- The key `""` is the root project (not a package entry).
- Entry name = the text after the **last** `node_modules/` in the key
  (`node_modules/a/node_modules/b` → `b`).
- `link: true` entries are workspace symlinks — skip them.
- Fields checked: `version`, `resolved`, `integrity`, `hasInstallScript`.

## package-lock.json — lockfileVersion 1

```json
{
  "lockfileVersion": 1,
  "dependencies": {
    "lodash": {
      "version": "4.17.21",
      "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
      "integrity": "sha512-…",
      "dependencies": { "nested": { "version": "1.0.0" } }
    }
  }
}
```

Walk `dependencies` recursively; each node is an entry. Version 1 has no `hasInstallScript`.

## pnpm-lock.yaml (light scan in `install-audit`)

- Package entry keys look like `  lodash@4.17.21:` or `  '@scope/pkg@1.0.0':`
- `tarball:` lines hold a URL; `integrity:` lines hold the hash.
- Install Guard reads: tarball host (LK-301/302/306), integrity (LK-309), package name
  typosquats (LK-308).

## yarn.lock v1 (light scan in `install-audit`)

```
lodash@^4.17.21:
  version "4.17.21"
  resolved "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz"
  integrity sha512-…
```

- Block headers at column 0 hold the package name before the first `@`.
- `resolved` and `integrity` lines belong to the block above them.

## Diff basics

- Compare by `(name, version)`.
- Added = in after only; removed = in before only; changed = same name, different version set.
- Only added entries are checked with the LK rules; pre-existing findings are not repeated.
- A lockfile saved before the install can be produced with `cp package-lock.json before.json`
  (or `git show HEAD:package-lock.json > before.json`).
