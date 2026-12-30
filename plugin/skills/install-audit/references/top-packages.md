# Bundled top-package lists (snapshot 2026-12)

These are the names the offline name check compares against (typosquat rules NM-107, NM-108,
PY-405, PY-406, LK-308). They are the most-downloaded packages of each ecosystem as of 2026-12.
The lists are a comparison table for misspellings — not an allowlist, and not exhaustive.

## npm (unscoped) — 177 names

- `lodash`, `lodash-es`, `react`, `react-dom`, `axios`, `express`, `typescript`, `next`, `vue`, `svelte`
- `nuxt`, `astro`, `chalk`, `colors`, `commander`, `debug`, `dotenv`, `eslint`, `prettier`, `webpack`
- `vite`, `zod`, `uuid`, `glob`, `minimatch`, `semver`, `tar`, `ws`, `socket.io`, `socket.io-client`
- `mongoose`, `sequelize`, `cors`, `body-parser`, `jsonwebtoken`, `bcrypt`, `bcryptjs`, `passport`, `nodemon`, `ts-node`
- `tsx`, `jest`, `vitest`, `mocha`, `playwright`, `puppeteer`, `sharp`, `node-fetch`, `cross-env`, `rimraf`
- `mkdirp`, `yargs`, `inquirer`, `ora`, `picocolors`, `clsx`, `classnames`, `tailwindcss`, `postcss`, `autoprefixer`
- `sass`, `styled-components`, `framer-motion`, `lucide-react`, `recharts`, `redux`, `react-router`, `react-router-dom`, `react-hook-form`, `formik`
- `yup`, `date-fns`, `dayjs`, `moment`, `ramda`, `immer`, `rxjs`, `three`, `d3`, `chart.js`
- `undici`, `nodemailer`, `stripe`, `firebase`, `prisma`, `sqlite3`, `pg`, `mysql2`, `redis`, `ioredis`
- `fastify`, `koa`, `esbuild`, `rollup`, `turbo`, `ajv`, `joi`, `validator`, `sanitize-html`, `helmet`
- `morgan`, `compression`, `cookie-parser`, `multer`, `nanoid`, `slugify`, `marked`, `remark`, `gray-matter`, `js-yaml`
- `cheerio`, `xml2js`, `fast-xml-parser`, `protobufjs`, `graphql`, `swr`, `zustand`, `recoil`, `mobx`, `react-icons`
- `react-select`, `antd`, `bootstrap`, `electron`, `expo`, `react-native`, `tslib`, `core-js`, `whatwg-fetch`, `regenerator-runtime`
- `color`, `ms`, `through2`, `readable-stream`, `inherits`, `safe-buffer`, `supports-color`, `has-flag`, `p-limit`, `p-locate`
- `find-up`, `locate-path`, `path-exists`, `strip-ansi`, `ansi-regex`, `wrap-ansi`, `string-width`, `emoji-regex`, `is-fullwidth-code-point`, `signal-exit`
- `onetime`, `mimic-fn`, `restore-cursor`, `cli-cursor`, `is-interactive`, `is-unicode-supported`, `log-symbols`, `kleur`, `boxen`, `chokidar`
- `execa`, `cross-spawn`, `which`, `isexe`, `path-key`, `shebang-command`, `shebang-regex`, `npm-run-path`, `get-stream`, `merge-stream`
- `pump`, `end-of-stream`, `once`, `wrappy`, `minipass`, `lru-cache`, `yallist`

## npm (scoped) — exact match only — 28 names

- `@types/node`, `@types/react`, `@types/react-dom`, `@prisma/client`, `@supabase/supabase-js`, `@tanstack/react-query`
- `@reduxjs/toolkit`, `@apollo/client`, `@mui/material`, `@chakra-ui/react`, `@remix-run/react`, `@capacitor/core`
- `@anthropic-ai/sdk`, `@google/generative-ai`, `@aws-sdk/client-s3`, `@vercel/analytics`, `@next/mdx`, `@testing-library/react`
- `@testing-library/jest-dom`, `@playwright/test`, `@typescript-eslint/parser`, `@typescript-eslint/eslint-plugin`, `@eslint/js`, `@vitejs/plugin-react`
- `@tailwindcss/postcss`, `@modelcontextprotocol/sdk`, `@sentry/node`, `@sentry/browser`

## PyPI — 105 names (compare after PEP 503 normalization)

- `requests`, `urllib3`, `certifi`, `idna`, `chardet`, `charset-normalizer`, `six`, `setuptools`, `wheel`, `pip`
- `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `scikit-learn`, `torch`, `torchvision`, `tensorflow`, `transformers`
- `tokenizers`, `huggingface-hub`, `openai`, `anthropic`, `langchain`, `langchain-core`, `llama-index`, `tiktoken`, `pillow`, `opencv-python`
- `imageio`, `beautifulsoup4`, `colorama`, `pyyaml`, `python-dateutil`, `attrs`, `jinja2`, `markupsafe`, `werkzeug`, `flask`
- `django`, `fastapi`, `uvicorn`, `starlette`, `pydantic`, `pydantic-core`, `sqlalchemy`, `psycopg2`, `psycopg2-binary`, `pymongo`
- `redis`, `celery`, `click`, `gunicorn`, `aiohttp`, `httpx`, `websockets`, `python-dotenv`, `pyjwt`, `cryptography`
- `passlib`, `bcrypt`, `boto3`, `botocore`, `google-auth`, `google-api-python-client`, `pytest`, `black`, `ruff`, `mypy`
- `flake8`, `isort`, `tqdm`, `rich`, `typer`, `pyinstaller`, `lxml`, `html5lib`, `packaging`, `regex`
- `joblib`, `dill`, `filelock`, `requests-toolbelt`, `python-multipart`, `email-validator`, `itsdangerous`, `marshmallow`, `ujson`, `orjson`
- `msgpack`, `protobuf`, `grpcio`, `mcp`, `instructor`, `litellm`, `ollama`, `cohere`, `wget`, `pycryptodome`
- `paramiko`, `openpyxl`, `xlsxwriter`, `pypdf`, `pdfplumber`

## Combosquat suffixes

A package `<top-name><suffix>` that is not itself in the list above is flagged (NM-108 / PY-406, medium):

`-utils`, `-tools`, `-helper`, `-helpers`, `-sdk`, `-cli`, `-api`, `-js`, `-node`, `-client`, `-server`, `-plus`, `-pro`, `-python`, `-py`, `-official`

