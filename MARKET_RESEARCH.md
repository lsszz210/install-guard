# Market research — Install Guard (2026-12-30)

Run: 플러그인 일일 개발·배포 정식 5회차. Platform focus: **Claude Code native** (Claude
directory submission path `plugin`) with Antigravity / Gemini CLI compatibility and a Codex
(`.codex-plugin/plugin.json`) compatibility manifest for GPT/Codex hosts. All star counts and
search results were read from the GitHub API, GitHub Trending and the public web on
2026-12-30 (Asia/Seoul).

## 1. Decision

**Build Install Guard**: an offline, deterministic audit of a repository's dependency
**install surface** — the files that decide what `npm install` / `pip install` will run or
pull — before anyone runs the install. 48 rules across five families (package.json
lifecycle scripts, `.npmrc`, lockfiles, Python requirement files, CI install hygiene) plus an
offline name-level typosquat check, an install-safe lockfile diff, a stdlib CLI and a
Markdown-only Claude/Antigravity/Gemini/Codex plugin.

One-line positioning: *the pre-install check that tells you, from your own repo, which
lifecycle script, registry override, lockfile URL or misspelled dependency would run code at
install time — with rule IDs, an Install Safety Score and nothing uploaded.*

Why now: install-time attacks dominated 2026. In August 2026 the Shai-Hulud / ChainDrop worm
republished 1,557 poisoned versions across 435 npm packages in about two hours (2,225
component versions counted by Sonatype; 1,300+ versions / ~2 billion monthly downloads in the
Singapore CSA advisory). December 2026 was still active: dependency-confusion waves on Dec 3,
4, 17, 24 and 28, including a scaffolding CLI that read `~/.npmrc` and exfiltrated the npm
token. The fix is boring and local: know what your repo will run before you install.

## 2. Candidate comparison

| Candidate | Demand signal | Competition (2026-12-30) | Fit | Verdict |
| --- | --- | --- | --- | --- |
| **Install Guard** — offline pre-install supply-chain audit (npm + PyPI + CI) | Shai-Hulud/ChainDrop Aug 2026 (2,225 versions); Dec 2026 dependency-confusion waves (Dec 3/4/17/24/28); PyPI ~1,800 malicious publications in Q1 2026, 1,148 typosquats Jan–Jun 2026 | GitHub search "supply chain claude plugin" = 42 repos, all tiny (★4–19) and mostly runtime interceptors/SaaS feeders; no Markdown-only offline repo audit with rule IDs; commercial tools (Socket, Snyk, Sonatype) are SaaS, account/paid | Distinct from our 7 plugins (Release Guard = own-repo secrets/PII; Vibe Ship Review = pre-ship review; MCP Preflight = MCP config); deterministic; fits Claude unverified-org rules; useful to every vibe-coded repo | **Selected** |
| Prompt-injection static review of LLM call sites | OWASP LLM01 #1; AI apps everywhere | Runtime guardrails/proxies already exist: `MaxwellCalkin/sentinel-ai` ★30, `Reider85/OryaSecurity` ★19, `agustin-disalvo/brickwall` ★2, `Aditya-0519/promptshield` ★2, plus garak/promptfoo | Static "is this prompt injectable" is heuristic with high false positives; less deterministic | Deferred |
| Accessibility audit (WCAG) | EAA enforcement, ADA Title II deadline 2026-04 | Crowded: `seo-skills/seo-audit-skill` ★1,311, `Ashutos1997/claude-design-auditor-skill` ★113, `avivgerz-hue/unslop` ★109 (72 UI rules), axe/lighthouse/pa11y | Saturated, overlaps Vibe Ship Review UX checks | Rejected |
| OSS license compliance checker | Steady, not time-bound | Classic tools: `HansHammel/license-compatibility-checker` ★93, `pilosus/pip-license-checker` ★78, `action-pip-license-checker` ★57 | Legal nuance, weaker urgency signal | Rejected |
| GitHub Actions hardening | Hot: Dec 2026 first-party lockfile tooling | `suzuki-shunsuke/pinact` ★1,284, `azat-io/actions-up` ★672, `github/gh-actions-lock` ★456 (Dec 2026), zizmor | First-party tooling just landed; crowded | Rejected as a standalone (kept as HY-501…506 inside Install Guard) |
| Env var / `.env.example` drift audit | Small | `drawliin/envlint` ★3, `bdev-ia/env-drift-auditor` ★1, `dalsc-dev/env-sentinel` ★1, ★0–3 cluster | Weak demand signal; Release Guard already covers leaked `.env` | Rejected |
| Nunchi Grant Claude/GPT variant | Same as 2026-12-27 topic | None direct | Repeats the previous theme; rotation favours a new topic | Deferred (later rotation) |

## 3. Demand evidence

**The August 2026 worm (why install time is the attack surface):**

- JFrog Security Research, 2026-08-04: new Shai-Hulud variant compromised `keyv`, `cacheable`
  and 400+ packages / 1,700+ versions; `preinstall` hooks run the payload; **npm 12+ does not
  run `preinstall` hooks by default**.
  <https://research.jfrog.com/post/shai-hulud-is-back-august/>
- Sonatype, 2026-08-05: **2,225 component versions** affected; advises reviewing
  `package.json`, lockfiles, SBOMs and **suspicious changes to `.claude/settings.json` or
  `.vscode/tasks.json`**.
  <https://www.sonatype.com/blog/mini-shai-hulud-npm-attack-more-than-2200-components-impacted>
- CSA Singapore advisory AD-2026-009, 2026-08-06: 1,300+ compromised package versions,
  ~2 billion monthly downloads; recommends dependency allowlisting and integrity verification.
  <https://www.csa.gov.sg/alerts-and-advisories/advisories/ad-2026-009/>
- Semgrep, 2026-08-04: ChainDrop republished **1,557 poisoned versions across 435 packages in
  ~2 hours**; every compromised release wires an obfuscated loader into the preinstall hook —
  installing is enough to execute it. <https://semgrep.dev/blog/2026/its-not-npm-ver-yet-...>

**December 2026 (why the topic is current today):**

- Vigilance, 2026-12-24: eight npm packages under internal-looking `mtsso-*` / `oa-skill`
  names shipped `postinstall` beacons (dependency-confusion pattern).
  <https://vigihq.com/attacks/mtsso-npm-dependency-confusion-2026>
- Vigilance, 2026-12-28: `apmixbot` / `@apmixbot/dsh-api-gateway` dependency-confusion wave,
  26 packages, `postinstall.js` beacon. <https://vigihq.com/attacks/apmixbot-npm-2026>
- OSV MAL-2026-22022, 2026-12-17: `create-shopnex-app@3.56.5` — postinstall reads `~/.npmrc`,
  extracts `_authToken` and POSTs it with hostname/user/cwd to a Worker endpoint.
  <https://osv.dev/vulnerability/MAL-2026-22022>
- OSV MAL-2026-21415, 2026-12-04: `com.unity.localization` on npm — postinstall beacon,
  dependency-confusion mirror of a Unity internal package. <https://osv.dev/vulnerability/MAL-2026-21415>
- GitHub Advisory GHSA-8h58-7frj-rpwr, 2026-12-03: `coinme-discover` postinstall phone-home
  with an implausibly high version (99.0.1). <https://github.com/advisories/GHSA-8h58-7frj-rpwr>

**Python / typosquatting base rate:**

- Safeguard, 2026-07-26: **1,148 PyPI typosquats flagged Jan–Jun 2026** (~190/month);
  requests, numpy, pandas, beautifulsoup4, colorama, pyyaml, python-dateutil are the most
  impersonated. <https://safeguard.sh/resources/blog/pypi-typosquatting-and-malicious-package-report>
- Safeguard, 2026-04-05: ~1,800 malicious PyPI publications in Q1 2026; **62% targeted
  AI/ML/data tooling**; install-time execution is the primary trigger.
  <https://safeguard.sh/resources/blog/pypi-malicious-package-trends-q1-2026>
- ShieldedStack, 2026-06-20: dependency confusion still effective; **Levenshtein name checks**
  listed as a required detection heuristic. <https://shieldedstack.com/state-of-the-software-supply-chain/>
- arXiv 2610.01263, 2026-10-15: 999 verified OSS incidents — typosquatting 20.0%,
  dependency confusion 18.5%, malicious builds 22.4%.
  <https://arxiv.org/abs/2610.01263>

**Who will use it**: indie developers and vibe coders who run `npm install` on packages they
met five minutes ago (Lee's own Claude/Codex/Antigravity workflows included), small teams
without a paid SCA service, agencies auditing a client repository before a build, and Korean
developers who write `.npmrc` / `requirements.txt` by hand.

## 4. Competition (GitHub API, 2026-12-30)

| Repo | ★ | Updated | What it is | Gap vs. Install Guard |
| --- | --- | --- | --- | --- |
| `0xSteph/patient-zero` | 19 | 2026-12-29 | Security scanner / gatekeeper for Claude Code agent skills, plugins, MCP servers before install | Audits what you *install as an agent component*, not your npm/PyPI dependency install surface; no repo rules of our kind |
| `DNSZLSK/muad-dib` | 16 | 2026-12-30 | Real-time npm/PyPI supply-chain threat detection (AST, behavioral chains, IOC feeds) | Needs feeds/runtime; not a Markdown-only plugin; no repo diff workflow |
| `sbom-tool/gh-guard` | 15 | 2026-03-22 | CI/CD supply-chain hardening Claude Code plugin for Rust projects | Rust/CI focus, not JS/Python install surface |
| `danielwanwx/leakwall` | 13 | 2026-03-31 | Pre-publish supply-chain scanner for npm/pip (sourcemaps, typosquats) | Pre-publish (own package), not pre-install (dependency tree) |
| `nexlabz/snare` | 12 | 2026-12-28 | Supply-chain malware scanner for Git repos (committed droppers) | Looks for droppers in repo files, not install behaviour |
| `Security-Phoenix-demo/…Shai-Hulud-V2…scanner` | 11 | 2026-11-20 | Script to check if Shai-Hulud packages are installed | Fixed IOC list, one campaign, no plugin |
| `nisconder/npm-safe` | 10 | 2026-12-29 | Local-first npm supply-chain scanner (static + optional LLM), CLI/CI | npm only, CLI/desktop, no Claude/Antigravity skill packaging, no rule-ID reports |
| `attach-dev/attach-guard` | 7 | 2026-06-03 | Claude Code plugin intercepting package installs across npm/pip/Go/Cargo | Requires install interception (hooks/runtime); Markdown-only Claude directory submissions cannot ship hooks |
| Commercial: Socket.dev, Snyk, Sonatype, Endor Labs | — | — | SaaS dependency-firewall / SCA with malicious-package feeds | Account, network and usually paid; the offline repo audit before install is free here |

Search totals on 2026-12-30: `supply chain claude plugin` = 42 repos (max ★19),
`npm supply chain security scanner` = 87 repos (max ★19), `prompt injection scanner LLM app` = 35
(max ★30). GitHub Trending weekly (2026-12-30) is dominated by agent skills (e.g.
`nextlevelbuilder/ui-ux-pro-max-skill` 176k★, `mcoreyhaines31/marketingskills` 69k★) — a
security skill with a deterministic, reproducible score is a differentiator, not a me-too.

## 5. Gap this plugin fills

1. **Pre-install, not post-publish or post-compromise.** Most OSS scanners look for malware in
   the repo or in installed `node_modules`; Install Guard reads `package.json`, `.npmrc`,
   lockfiles, Python requirement files and CI workflows and says what an install *would run*.
2. **Markdown-only plugin packaging.** Claude directory submissions from unverified orgs
   accept skills/agents in Markdown + JSON; runtime interceptors (`attach-guard`-style) need
   hooks. Install Guard's rules live in one catalogue (`rules-catalog.md`) that both a Claude
   session and the optional stdlib CLI apply identically.
3. **Rule IDs + score + deterministic verdict** (`CLEAR / REVIEW / BLOCK`), one finding per
   rule per file — diffable across commits and comparable across repos.
4. **A safe next step, not just a warning.** `package-check` (name-level) and `lockfile-diff`
   (what did this install add) turn the audit into a workflow, plus a runbook and incident
   checklist drawn from the 2026 advisories.
5. **Three platforms, one bundle.** Claude Code plugin (`plugin/.claude-plugin/plugin.json`),
   Antigravity plugin (`.antigravity-plugin/plugin.json`) and Gemini CLI extension
   (`gemini-extension.json` + `rules/GEMINI.md`), plus a Codex/GPT compatibility manifest
   (`.codex-plugin/plugin.json` → `skills: "./skills/"`). OpenAI directory upload stays
   blocked by the pending `Identity in review` verification (unchanged since 2026-12-26), so
   the GPT path is a compatibility manifest + guide this round.

## 6. Platform rotation note

Rounds 1–4 shipped Claude+AG (Shorts SEO Studio), AG/Gemini (Nunchi Grant), Claude+AG/Gemini
(MCP Preflight), Claude (AI Disclosure Guard). Round 5 returns to a Claude-directory-first
bundle with AG/Gemini compatibility and adds a **Codex/GPT-compatible manifest + skills**
(the same `skills/` folder a ChatGPT/Codex host loads) plus the standalone stdlib CLI that
works in any host, including ChatGPT/Codex terminals.
