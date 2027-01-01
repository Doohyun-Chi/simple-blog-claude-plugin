---
name: blog-writing
description: chidoo.me 블로그 글을 초안으로 쓰거나 교정·요약·이어쓰기할 때 사용한다.
---

# blog-writing

글쓰기 하네스(`harness-for-writing`)를 읽고 그 기준으로 블로그 글을 작성, 교정, 요약, 이어쓰기한다.

## 1. 하네스 읽기

slug는 `harness-for-writing`이다. `${CLAUDE_PLUGIN_ROOT}/harness-reading.md`를 읽고 그대로 따른다. 캐시 폴더는 `${CLAUDE_PLUGIN_DATA}/harness`다. 작업에 필요한 섹션만 읽는다.

캐시도 없을 때의 최소 규칙: 평서체로 간결하게 쓰고, 새 글은 항상 draft로 저장한다.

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
