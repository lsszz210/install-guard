# Name pattern rules and worked examples

## Distance

Damerau-Levenshtein (optimal string alignment): insertion, deletion, substitution and an
adjacent swap each cost 1.

| Distance | Candidate length | Kind | Severity | Rule |
| --- | --- | --- | --- | --- |
| 0 (exact) | any | clean | — | — |
| separator variant (PyPI) | any | `sep_variant` | high | PY-405 |
| 1 | ≥ 4 | `typo1` | high | NM-107 / PY-405 |
| 2 (only if no distance-1 match) | ≥ 10 | `typo2` | medium | NM-108 / PY-406 |
| combosquat | any | `combosquat` | medium | NM-108 / PY-406 |

A name of length 3 or less is never typo-compared (too many false matches).

## Examples — npm

| Name | Result |
| --- | --- |
| `lodash` | clean (exact) |
| `@types/node` | clean (scoped exact) |
| `@types/lodash` | clean (package part is an exact top name) |
| `lodahs` | `typo1` → lodash (high) |
| `axois` | `typo1` → axios (high) |
| `expres` | `typo1` → express (high) |
| `@types/lodahs` | `typo1` → lodash (high) |
| `express-utils` | `combosquat` → express (medium) |
| `express-validator` | clean (suffix not in the list) |
| `lodash-es` | clean (it is itself in the top list) |
| `node-fetchy` | `typo1` → node-fetch (high, one insertion) |
| `nod-fetchy` | `typo2` → node-fetch (medium, length 10) |

## Examples — PyPI (compare after PEP 503 normalization)

| Name | Result |
| --- | --- |
| `requests` | clean |
| `Requests` | clean (case-insensitive exact) |
| `python-dateutil` | clean |
| `python_dateutil` | `sep_variant` → python-dateutil (high) |
| `reqeusts` | `typo1` → requests (high) |
| `beautifulsuop4` | `typo1` → beautifulsoup4 (high) |
| `requests-utils` | `combosquat` → requests (medium) |

## Safe install recipe

npm:

1. `npm view <name> name version dist-tags scripts repository.url maintainers time.modified`
2. `npm install --ignore-scripts <name>`
3. `npm rebuild <name>` — only after reading the package's preinstall/install/postinstall scripts
4. inspect the new lockfile entries (`install-guard diff --before <old> --after <new>`)

PyPI:

1. `pip download --no-deps --no-binary :all: <name> -d ./review` — read `setup.py` / build hooks
2. `pip install --no-deps --no-build-isolation <name>` — after review
3. check the project links, owner and release history on pypi.org before installing
