---
name: blog-writing
description: chidoo.me 블로그 글을 초안으로 쓰거나 교정·요약·이어쓰기할 때 사용한다.
---

# blog-writing

글쓰기 하네스(`harness-for-writing`)를 읽고 그 기준으로 블로그 글을 작성, 교정, 요약, 이어쓰기한다.

## 1. 하네스 읽기

공통 규칙(캐시 경로, 버전 확인, 섹션 단위 읽기)은 아래 「하네스 읽기 규칙」을 따른다.

- slug: `harness-for-writing`
- 작업에 필요한 섹션만 읽는다. 하네스 전체를 컨텍스트에 넣지 않는다.
- 같은 세션에서 이미 읽은 섹션은 다시 읽지 않는다.

## 2. 이어쓰기일 때

같은 시리즈의 글이면 `search_posts` 또는 `list_posts`로 찾고, `read_post`로 최근 2~3편만 읽어 흐름과 용어를 맞춘다.

## 3. 작성

하네스 기준으로 쓴다. 근거가 없는 수치, 날짜, 결정은 본문에 `[확인 필요]`로 표시한다.

## 4. 저장

- 새 글: `create_post`로 항상 **draft**로 저장한다.
- 초안 수정: `read_post`로 최신본을 받은 뒤 `update_post`로 고친다.
- 발행된 글: 고치지 않는다. 원문, 수정안, 이유를 표로 보여준다.

## 5. 보고

사용자에게 제목, slug, `[확인 필요]` 위치를 알린다. 하네스 버전을 쓴 경우 버전도 함께 적는다.

---

## 하네스 읽기 규칙

Claude Code 플러그인 디렉터리 `${CLAUDE_PLUGIN_DATA}` 아래에 캐시를 둔다. 캐시 파일 이름은 `{slug}.v{version}.md`, 위치는 `${CLAUDE_PLUGIN_DATA}/harness/`다.

1. `read_post_section_structure(slug)`로 글의 `version`과 섹션 목록을 받는다. 본문은 오지 않는다.
2. 같은 버전의 캐시(`${CLAUDE_PLUGIN_DATA}/harness/{slug}.v{version}.md`)가 있으면 섹션 목록을 보고 필요한 섹션만 캐시에서 읽는다.
3. 캐시가 없거나 버전이 다르면 `read_post(slug)`로 한 번 받아 `${CLAUDE_PLUGIN_DATA}/harness/{slug}.v{version}.md`에 저장한다. 같은 slug의 이전 버전 파일은 지운다.
4. 블로그에 연결되지 않으면 그 slug의 가장 최근 캐시로 작업하고, 쓴 버전을 사용자에게 알린다. 캐시도 없으면 아래 최소 규칙만으로 작업한다.
5. 캐시 파일은 고치지 않는다. 하네스를 고칠 때는 블로그 글을 고친다.

최소 규칙(캐시도 없을 때): 평서체로 간결하게 쓰고, 새 글은 항상 draft로 저장한다.
