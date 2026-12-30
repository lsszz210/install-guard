# Install Guard (인스톨 가드)

**`npm install` / `pip install` 하기 전에 저장소의 의존성 설치 표면을 점검합니다.**

2026년 npm 생태계는 Shai-Hulud / ChainDrop 웜(2026년 8월 2,225개 패키지 버전 감염)과 반복된
dependency-confusion 공격을 겪었습니다. 2026년 12월에도 내부 패키지처럼 보이는 `mtsso-*`,
`oa-skill`, `@apmixbot/*` 이름으로 postinstall 비콘이 등록됐고, `~/.npmrc`를 읽어 설치자의 npm
토큰을 외부로 보내는 스캐폴딩 CLI도 있었습니다. 악성 코드는 패키지를 import 하기 전, **설치
시점**에 실행됩니다.

Install Guard는 Claude Code용 무료·오프라인·마크다운 전용 플러그인입니다(Antigravity, Gemini
CLI, Codex에서도 로드 가능). 의존성 파일을 읽고 48개 결정적 규칙으로 점검해 규칙 ID,
**Install Safety Score**(100점)와 **CLEAR / REVIEW / BLOCK** 판정을 돌려줍니다.

스크립트·훅·MCP 서버·바이너리·텔레메트리가 없습니다. 세션 안에서 로컬 파일만 읽으며,
아무것도 업로드하지 않습니다. 도구는 Read, Grep, Glob, LS뿐입니다.

> CLEAR는 "정적 위험 신호 없음"이지 안전 보증이 아닙니다.

## 무엇을 점검하나

스킬 3개, 결정적 규칙 48개:

| 스킬 | 규칙 | 찾는 것 |
| --- | --- | --- |
| `install-audit` | 48개 (NM·NC·LK·PY·HY) | **NM** package.json 라이프사이클 스크립트(preinstall/install/postinstall/prepare), 원격 코드·자격증명 패턴, git/URL/로컬 의존성, 와일드카드 버전, typosquat·combosquat 이름, `npm:` 별칭, 긴 인코딩 블롭, publishConfig, overrides · **NC** `.npmrc` 평문 토큰(마스킹), 비공식·http 레지스트리, 스코프 레지스트리, strict-ssl, onload-script, always-auth, audit · **LK** lockfile resolved 호스트, http, integrity 누락, `hasInstallScript`, 저장소 밖 경로, git 소스, typosquat 이름, sha1 integrity, 오래된 lockfile · **PY** extra-index-url, 비공식 index, trusted-host, find-links URL, git/URL 요구사항, 버전 미고정, typosquat 이름, setup.py 빌드 시점 코드 · **HY** CI action 핀, 권한 있는 트리거, write-all, curl 파이프 셸, npm install 대신 npm ci, engines.npm, .npmrc 누락 |
| `package-check` | NM-107/108, PY-405/406 | 이 패키지 이름이 유명 패키지 오타인가? 오프라인 편집 거리 분석 + 안전 설치 절차. |
| `lockfile-diff` | 추가 항목에 LK-301…309 | 이번 설치로 무엇이 새로 들어왔나? 새 패키지, 설치 스크립트 패키지, 외부 레지스트리, typosquat 이름 + 침해 대응 체크리스트. |

읽기 전용 에이전트 `install-reviewer`가 결과를 재검토하고 판정을 승인합니다. 선택형 Python
CLI(`tools/`, 표준 라이브러리 전용)가 같은 규칙을 결정적으로 실행합니다: `scan`, `namecheck`,
`diff`, `rules`.

## 설치

```text
claude plugin marketplace add lsszz210/install-guard
claude plugin install install-guard@human-api-lab
```

로컬 체크아웃을 한 세션에 로드:

```text
claude --plugin-dir ./plugin
```

Antigravity / Gemini CLI:

```text
agy plugin install https://github.com/lsszz210/install-guard
gemini extensions install https://github.com/lsszz210/install-guard
```

## 사용

```text
/install-guard:install-audit --path .
/install-guard:package-check lodahs --ecosystem npm
/install-guard:lockfile-diff --before before-lock.json --after package-lock.json
```

그냥 물어도 됩니다: "이 프로젝트 npm install 안전한지 점검해줘", "이 패키지 이름 typosquat 아닌지
확인해줘", "npm install 후 뭐가 새로 들어왔는지 알려줘".

점검 결과는 `Install Safety Report.md`에 기록됩니다: 판정, 점수, 발견 표, 항목별 상세(근거·수정),
읽은 파일, 다음 단계, 한계.

## 점수

100점에서 시작해 critical 30, high 15, medium 7, low 2를 뺍니다(info 0).
BLOCK = critical 있음 또는 60 미만 · REVIEW = high/medium 있음 또는 90 미만 · CLEAR = 그 외.

## 한계

- 지정한 폴더의 정적 검토만 합니다. 다운로드·설치·실행하지 않으며 레지스트리·권고 DB·악성코드
  DB를 조회하지 않습니다.
- 이름 검사는 내장 인기 패키지 목록(2026-12 기준)과의 비교이며, CLEAR가 안전을 뜻하지 않습니다.
- 256 KiB 초과 파일, 심볼릭 링크, 바이너리, `node_modules`, 가상환경은 건너뜁니다.

## 개인정보·보안

- 네트워크·텔레메트리·계정 없음. 도구: Read, Grep, Glob, LS.
- 자격증명을 그대로 출력하지 않음(마스킹된 발췌만).
- `PRIVACY.md`, `SECURITY.md` 참고.

## 라이선스

MIT · © 2026 Sangseon Lee / Human API Lab
