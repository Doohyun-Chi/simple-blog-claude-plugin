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

## claude.ai 블로그 커넥터를 이미 쓰는 경우

claude.ai에 blog 커넥터가 연결되어 있으면 같은 도구가 두 벌이 됩니다. `/mcp`에서 플러그인의 `blog` 서버를 끄세요.

## 사용

- 스킬: `/blog-harness:blog-writing`, `/blog-harness:architecture-design`, `/blog-harness:decision-watch`
- 에이전트: `claude --agent blog-harness:architect`, `claude --agent blog-harness:developer`

## 웹에서 한 결정으로 에이전트 깨우기 (선택)

에이전트가 설계 글에 PENDING 결정을 남기면, 글의 ADR 화면에서 승인하거나 철회했을 때 에이전트가 알아차리게 할 수 있습니다. 에이전트가 `scripts/watch_decisions.py`를 Monitor 도구로 띄워 30초마다, 최대 30분 동안 확인합니다. Python 3.9 이상이 필요합니다.

Claude Code는 플러그인에 저장한 `Blog API key`를 이 스크립트에 넘겨주지 않습니다. 같은 키를 환경 변수로 넣고 그 터미널에서 Claude Code를 시작합니다.

```sh
read -rs BLOG_MCP_KEY && export BLOG_MCP_KEY   # 키를 붙여 넣고 Enter. 화면과 셸 기록에 남지 않습니다
claude
```

- `BLOG_MCP_KEY`는 그 세션에서 실행하는 모든 명령이 읽을 수 있습니다.
- `BLOG_BASE_URL`로 블로그 주소를 바꿉니다. 기본값은 `https://blog.chidoo.me`이고, `http`는 localhost만 됩니다. 이 변수는 스크립트에만 쓰이고 blog MCP 서버의 주소는 바꾸지 않습니다.
- 변수를 넣지 않아도 플러그인의 나머지는 그대로 동작합니다. 웹에서 답한 뒤 콘솔에서 알려 주면 됩니다.

테스트: `python3 -m unittest discover -s tests`

설계 글: https://blog.chidoo.me/post/architecture-for-blog-harness-plugin

## 라이선스

PolyForm Noncommercial License 1.0.0. 자세한 내용은 [LICENSE](LICENSE)를 보세요.
