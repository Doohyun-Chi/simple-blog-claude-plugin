---
name: architecture-design
description: 운영 중인 시스템의 변경이나 큰 기능의 설계 글을 블로그에 초안으로 쓸 때 사용한다.
---

# architecture-design

아키텍처 하네스(`harness-for-architecture`)와 설계 템플릿을 읽고 설계 글을 초안으로 작성한다.

## 1. 템플릿 고르기

`list_templates`로 목록을 보고 고른다.

- 운영 시스템의 추가·수정: `template-architecture-tdd`
- 큰 기능: `template-architecture-rfc`

## 2. 하네스와 템플릿 읽기

`harness-for-architecture`와 고른 템플릿 각각에 아래 「하네스 읽기 규칙」을 적용한다. 템플릿의 섹션 구조에 맞춰 필요한 섹션만 읽는다.

## 3. 작성

템플릿 섹션에 맞춰 쓴다. 사용자가 준 문제 정의와 서비스 흐름을 기준으로 하고, 모르는 값은 `[확인 필요]`로 표시한다.

## 4. 저장

`create_post`로 항상 **draft**로 저장한다.

## 5. 보고

slug와 리뷰가 필요한 위치(`[확인 필요]` 목록)를 알린다. 사용한 하네스와 템플릿의 버전도 적는다.

---

## 하네스 읽기 규칙

캐시 파일 이름은 `{slug}.v{version}.md`, 위치는 `${CLAUDE_PLUGIN_DATA}/harness/`다.

1. `read_post_section_structure(slug)`로 `version`과 섹션 목록을 받는다. 본문은 오지 않는다.
2. 같은 버전의 캐시(`${CLAUDE_PLUGIN_DATA}/harness/{slug}.v{version}.md`)가 있으면 필요한 섹션만 캐시에서 읽는다.
3. 없거나 버전이 다르면 `read_post(slug)`로 한 번 받아 캐시에 저장하고, 같은 slug의 이전 버전 파일은 지운다.
4. 블로그에 연결되지 않으면 가장 최근 캐시로 작업하고 그 버전을 알린다. 캐시도 없으면 템플릿 섹션 구조만 따라 쓰고, 모든 값을 `[확인 필요]`로 둔다.
5. 캐시 파일은 고치지 않는다.
