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

slug는 `harness-for-architecture`와 고른 템플릿이다. 각각에 `${CLAUDE_PLUGIN_ROOT}/harness-reading.md`를 읽고 그대로 따른다. 캐시 폴더는 `${CLAUDE_PLUGIN_DATA}/harness`다. 템플릿은 섹션 구조에 맞춰 필요한 섹션만 읽는다.

캐시도 없을 때의 최소 규칙: 템플릿 섹션 구조만 따라 쓰고, 모든 값을 `[확인 필요]`로 둔다.

## 3. 작성

템플릿 섹션에 맞춰 쓴다. 사용자가 준 문제 정의와 서비스 흐름을 기준으로 하고, 모르는 값은 `[확인 필요]`로 표시한다.

## 4. 저장

`create_post`로 항상 **draft**로 저장한다.

## 5. 보고

slug와 리뷰가 필요한 위치(`[확인 필요]` 목록)를 알린다. 사용한 하네스와 템플릿의 버전도 적는다.
