# blog-harness

chidoo.me 블로그의 하네스(글쓰기·설계 기준)를 Claude Code에서 쓰게 해 주는 플러그인입니다. blog MCP 서버, 글쓰기·설계 스킬, 아키텍트·개발 역할 에이전트를 묶습니다. 하네스 본문은 블로그에 두고, 플러그인은 그것을 읽는 방법만 알려 줍니다.

## 설치

Claude Code 세션에서 실행합니다.

```text
/plugin marketplace add Doohyun-Chi/simple-blog-claude-plugin
/plugin install blog-harness@chidoo
```

- 설치 범위는 **user scope**를 고릅니다.
- 플러그인이 활성화되면 `Blog API key`를 묻습니다. 블로그의 개인화 페이지에서 발급한 키를 넣습니다. 키는 OS의 보안 저장소에 저장됩니다.
- 설치 후 Claude Code를 다시 시작합니다.
- 키를 바꿀 때는 `/plugin configure blog-harness@chidoo`를 씁니다.

## 업데이트

터미널에서 두 명령을 순서대로 실행하고 Claude Code를 다시 시작합니다. 첫 명령을 빼면 새 버전을 찾지 못합니다.

```sh
claude plugin marketplace update chidoo
claude plugin update blog-harness@chidoo
```

0.1.0에서 올리면 스킬 `decision-watch`와 `worklog`가 추가됩니다. 둘이 쓰는 스크립트에는 다음이 필요합니다.

| 스크립트 | Python | 환경 변수 | 네트워크 |
| --- | --- | --- | --- |
| `watch_decisions.py` (웹 결정 알림, 선택) | 3.9 이상 | `BLOG_MCP_KEY` | 블로그. 기본값은 운영 주소 `https://blog.chidoo.me` |
| `session_usage.py` (작업 시간과 토큰) | 3.9 이상 | 없음 | 쓰지 않음 |

`python3` 명령으로 실행하며, 따로 설치할 패키지는 없습니다.

## 하네스 캐시

블로그에서 읽은 하네스는 플러그인 데이터 폴더(`~/.claude/plugins/data/` 아래)에 버전별로 저장해 다시 씁니다. Claude Code가 `~/.claude` 아래를 민감한 경로로 다루므로 저장할 때 권한을 물을 수 있습니다. 거절해도 동작하지만, 다음 세션에서 하네스 전체를 다시 받습니다.

## claude.ai 블로그 커넥터를 이미 쓰는 경우

claude.ai에 blog 커넥터가 연결되어 있으면 같은 도구가 두 벌이 됩니다. `/mcp`에서 플러그인의 `blog` 서버를 끄세요.

## 사용

- 스킬: `/blog-harness:blog-writing`, `/blog-harness:architecture-design`, `/blog-harness:decision-watch`, `/blog-harness:worklog`
- 에이전트: `claude --agent blog-harness:architect`, `claude --agent blog-harness:developer`

## 웹에서 한 결정으로 에이전트 깨우기 (선택)

에이전트가 설계 글에 PENDING 결정을 남기면, 글의 ADR 화면에서 승인하거나 철회했을 때 에이전트가 알아차리게 할 수 있습니다. 에이전트가 `scripts/watch_decisions.py`를 Monitor 도구로 띄워 30초마다, 최대 30분 동안 확인합니다. Python 3.9 이상이 필요합니다.

키는 환경 변수 `BLOG_MCP_KEY`로 넣습니다. 플러그인 설정에 넣은 것과 같은 키지만, 설정의 키는 스크립트에 전달되지 않아 따로 넣어야 합니다. 변수를 넣은 터미널에서 Claude Code를 시작합니다.

### macOS: 키체인에 보관하기

한 번 저장해 두면 매번 붙여 넣지 않아도 됩니다. 명령을 실행하면 키를 두 번 묻습니다. 입력한 키는 화면과 셸 기록에 남지 않습니다.

```sh
security add-generic-password -U -a "$USER" -s blog-mcp-key -w
```

불러올 때는 다음 줄을 `~/.zshrc`에 넣거나, Claude Code를 시작할 터미널에서만 실행합니다.

```sh
export BLOG_MCP_KEY="$(security find-generic-password -s blog-mcp-key -w)"
```

- 블로그에서 키를 갱신했으면 저장 명령을 다시 실행합니다. `-U`가 이전 키를 덮어씁니다. 그다음 새 터미널에서 불러오고 Claude Code를 다시 시작합니다.
- 지울 때는 `security delete-generic-password -s blog-mcp-key`를 씁니다.

### 다른 운영체제, 또는 한 번만 쓸 때

```sh
read -rs BLOG_MCP_KEY && export BLOG_MCP_KEY   # 키를 붙여 넣고 Enter. 화면과 셸 기록에 남지 않습니다
claude
```

### 알아 둘 것

- 변수를 넣은 터미널에서 시작한 모든 프로그램이 키를 읽을 수 있습니다. Claude Code가 실행하는 명령도 마찬가지입니다. `~/.zshrc`에 넣으면 모든 터미널이 그렇습니다.
- `BLOG_BASE_URL`로 블로그 주소를 바꿉니다. 기본값은 `https://blog.chidoo.me`이고, `http`는 localhost만 됩니다. 이 변수는 스크립트에만 쓰이고 blog MCP 서버의 주소는 바꾸지 않습니다.
- **알려진 제약:** `BLOG_MCP_KEY`가 없으면 자동 알림은 꺼집니다. Claude Code가 플러그인이나 MCP 설정에 저장한 키를 Monitor 스크립트에 넘겨주지 않기 때문입니다. 플러그인의 나머지는 그대로 동작하고, 웹에서 답한 뒤 콘솔에서 알려 주면 됩니다.

## 작업 시간과 토큰 기록하기

에이전트가 설계 글의 작업을 블로그의 Worklog에 기록할 때, 시간과 토큰은 `scripts/session_usage.py`가 Claude Code의 세션 기록 파일에서 읽습니다. Python 3.9 이상이 필요합니다. 로컬 파일만 읽고 네트워크를 쓰지 않으며, 대화 내용은 출력하지 않습니다.

- 기록 사이가 2분 이상 비면 활동 시간으로 세지 않습니다. 2분이 안 되는 기다림은 포함되고, 2분 넘게 아무 기록 없이 도는 도구는 빠집니다.
- 서브에이전트의 호출도 포함합니다. 따로 띄운 세션(`claude -p` 등)과, Claude Code가 세션 기록 파일에 남기지 않는 내부 호출은 빠집니다.
- 세션 기록 파일은 Claude Code의 내부 형식이라 업데이트로 바뀔 수 있고, 기본 30일 뒤에 지워집니다.

테스트: `python3 -m unittest discover -s tests`

설계 글: https://blog.chidoo.me/post/architecture-for-blog-harness-plugin

## 라이선스

PolyForm Noncommercial License 1.0.0. 자세한 내용은 [LICENSE](LICENSE)를 보세요.
