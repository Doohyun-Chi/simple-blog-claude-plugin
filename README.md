# chidoo-harness

chidoo.me 블로그의 하네스(글쓰기·설계 기준)를 Claude Code에서 쓰게 해 주는 플러그인입니다. blog MCP 서버, 글쓰기·설계 스킬, 아키텍트·개발 역할 에이전트를 묶습니다. 하네스 본문은 블로그에 두고, 플러그인은 그것을 읽는 방법만 알려 줍니다.

## 설치

Claude Code 세션에서 실행합니다.

```text
/plugin marketplace add Doohyun-Chi/simple-blog-claude-plugin
/plugin install chidoo-harness@chidoo
```

- 설치 범위는 **user scope**를 고릅니다.
- 플러그인이 활성화되면 `Blog API key`를 묻습니다. 블로그의 개인화 페이지에서 발급한 키를 넣습니다. 키는 OS의 보안 저장소에 저장됩니다.
- 설치 후 Claude Code를 다시 시작합니다.
- 키를 바꿀 때는 `/plugin configure chidoo-harness@chidoo`를 씁니다.

## claude.ai 블로그 커넥터를 이미 쓰는 경우

claude.ai에 blog 커넥터가 연결되어 있으면 같은 도구가 두 벌이 됩니다. `/mcp`에서 플러그인의 `blog` 서버를 끄세요.

## 사용

- 스킬: `/chidoo-harness:blog-writing`, `/chidoo-harness:architecture-design`
- 에이전트: `claude --agent chidoo-harness:architect`, `claude --agent chidoo-harness:developer`

설계 글: https://blog.chidoo.me/post/architecture-for-blog-harness-plugin

## 라이선스

PolyForm Noncommercial License 1.0.0. 자세한 내용은 [LICENSE](LICENSE)를 보세요.
