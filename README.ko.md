# Install Guard (인스톨 가드)

**`npm install` / `pip install` 하기 전에 저장소의 의존성 설치 표면을 점검합니다.**

Claude Code·Antigravity·Gemini CLI·Codex용 무료 오프라인 플러그인입니다. 의존성 파일을 읽어
48개 결정적 공급망 규칙을 적용하고, 규칙 ID와 **Install Safety Score**(100점),
**CLEAR / REVIEW / BLOCK** 판정을 돌려줍니다. `package-check`(패키지 이름 typosquat 검사),
`lockfile-diff`(설치 전후 lockfile 비교) 스킬도 함께 제공합니다. 다운로드·설치·실행·업로드는
없습니다.

> CLEAR는 "정적 위험 신호 없음"이지 안전 보증이 아닙니다.

플러그인 번들은 [`plugin/`](plugin/README.ko.md)에 있고(Claude 디렉터리 제출 대상), 저장소
루트에는 표준 라이브러리 전용 Python CLI(`tools/`), 예제, 테스트가 있습니다.

## 왜 (2026년 상황)

- Shai-Hulud / ChainDrop(2026년 8월): 약 2시간 동안 435개 패키지의 1,557개 버전 감염, 누적 2,225개 컴포넌트 버전.
- 2026년 12월 3·4·17·24·28일 dependency-confusion 공격 — 내부 패키지처럼 보이는 이름의 postinstall 비콘,
  `~/.npmrc`를 읽어 npm 토큰을 외부로 보낸 스캐폴딩 CLI.
- PyPI: 2026년 1분기 악성 배포 약 1,800건, 1~6월 typosquat 1,148건.
- npm 12+는 `preinstall` 훅을 기본으로 실행하지 않음 — 아직 대부분 저장소가 켜지 않은 무료 방어책.

출처와 경쟁 분석은 [`MARKET_RESEARCH.md`](MARKET_RESEARCH.md) 참고.

## 무엇을 점검하나

5개 계열 48개 규칙(전체 표: `plugin/skills/install-audit/references/rules-catalog.md`):

| 계열 | 규칙 | 예시 |
| --- | --- | --- |
| NM — package.json | 12 | preinstall/install/postinstall/prepare 스크립트, curl/wget/파이프 셸/node -e, `.npmrc`·`.ssh`·토큰 참조, git/URL/로컬 의존성, 와일드카드 버전, typosquat·combosquat 이름, `npm:` 별칭, 긴 base64 블롭, publishConfig, overrides |
| NC — .npmrc | 9 | 평문 `_authToken`/`_auth`/`_password`(마스킹), 비공식·http 레지스트리, 스코프 레지스트리, strict-ssl, onload-script, always-auth, audit=false, ignore-scripts 누락 |
| LK — lockfile | 10 | 외부 레지스트리 resolved URL, http, integrity 누락, `hasInstallScript`, 저장소 밖 경로, git 소스, typosquat 이름, sha1 integrity, 오래된 lockfile |
| PY — Python | 9 | `--extra-index-url`, 비공식 index, trusted-host, URL find-links, git/URL 요구사항, 버전 미고정, typosquat 이름, setup.py 빌드 시점 코드 |
| HY — CI·위생 | 8 | 태그/브랜치에 핀한 action, `pull_request_target` + PR head 체크아웃, write-all, curl 파이프 셸, npm install 대신 npm ci, engines.npm < 12, .npmrc 누락 |

스킬: `install-audit`, `package-check`, `lockfile-diff`. 에이전트: `install-reviewer`(읽기 전용).

## 설치

```text
claude plugin marketplace add lsszz210/install-guard
claude plugin install install-guard@human-api-lab
```

Antigravity / Gemini CLI:

```text
agy plugin install https://github.com/lsszz210/install-guard
gemini extensions install https://github.com/lsszz210/install-guard
```

Codex/GPT 호스트 호환: `plugin/.codex-plugin/plugin.json`이 같은 `skills/` 폴더를 선언합니다.
호스트가 `.codex-plugin` 매니페스트를 읽지 않으면 `plugin/skills/`를 Codex 스킬 폴더로 복사하세요.

## 선택형 CLI (`tools/`, Python 3.11+, 표준 라이브러리 전용)

```text
python3 tools/install_guard.py scan --path .
python3 tools/install_guard.py scan --path . --format md --out "Install Safety Report.md"
python3 tools/install_guard.py scan --path . --format json --fail-on high
python3 tools/install_guard.py namecheck --name lodahs [--ecosystem npm|pypi]
python3 tools/install_guard.py diff --before old-lock.json --after package-lock.json
python3 tools/install_guard.py rules
```

종료 코드: 0 정상 · 1 `--fail-on`(기본 high) 이상 발견 · 2 사용법 오류.
테스트: `cd tools && python3 -m unittest discover -s tests -t .` (335개).

## 점수

100 − (critical 30 · high 15 · medium 7 · low 2 · info 0), 0에서 멈춤.
BLOCK = critical 있음 또는 60 미만 · REVIEW = high/medium 있음 또는 90 미만 · CLEAR = 그 외.

## 개인정보·보안

네트워크·텔레메트리·계정 없음. 도구: Read, Grep, Glob, LS. 자격증명 값은 `****`로 마스킹.
`plugin/PRIVACY.md`, `plugin/SECURITY.md` 참고.

## 라이선스

MIT · © 2026 Sangseon Lee / Human API Lab
