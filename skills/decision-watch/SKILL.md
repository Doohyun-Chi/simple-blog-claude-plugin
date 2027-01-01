---
name: decision-watch
description: 블로그 설계 글에 PENDING 결정을 남기고 사람이 웹에서 답하기를 기다릴 때 사용한다.
---

# decision-watch

사람이 글의 ADR 화면에서 승인하거나 철회하면 세션을 깨우는 스크립트를 Monitor로 띄운다.

## 1. 키 확인

띄우기 전에 환경 변수 `BLOG_MCP_KEY`가 있는지만 확인한다. 다음 명령은 `set` 또는 `unset`만 출력한다.

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/watch_decisions.py" --check
```

`unset`이거나 명령이 거부되거나 실패하면 Monitor를 띄우지 않는다. 오류가 아니라 알려진 제약이다. 사용자에게 한 줄로 **한 번만** 알리고 다른 일을 계속한다: "자동 알림이 꺼져 있으니, 웹에서 답한 뒤 콘솔에서 알려 주세요. (켜는 방법: blog-harness README)" 같은 세션에서 다시 확인하거나 다시 알리지 않고, 키를 묻지 않는다.

## 2. 시작

`create_decision`으로 PENDING 결정을 남긴 뒤, 그 답이 있어야 다음 일을 할 수 있을 때 띄운다. Monitor 도구에 다음을 넘긴다.

- `command`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/watch_decisions.py" '{slug}' {cursor}`
- `timeout_ms`: `1800000` (기본값 5분이면 스크립트가 끝나기 전에 꺼진다)

`{slug}`는 인코딩하지 않은 글의 slug다. `{cursor}`는 다음과 같이 정한다.

- 방금 결정을 남겼으면 `create_decision`이 돌려준 `eventId`
- 이 스크립트를 다시 띄우면 마지막 출력의 `cursor=` 값
- 둘 다 없으면 `list_decision_events`의 `lastEventId`. 이 값을 먼저 받고 **그다음에** `read_decision_issue`로 이슈를 읽어, 아직 PENDING일 때만 띄운다. 순서가 바뀌면 그 사이의 답을 놓친다.

글 하나에 하나만 띄운다. 같은 글의 다른 결정도 함께 지켜본다. 기다리는 동안 다른 일을 계속해도 된다.

## 3. 출력을 받았을 때

- `event=… Answered. cursor=…`: 답이 왔다는 **신호일 뿐이다**. 출력의 action이나 status로 판단하지 않는다. `read_decision_issue`로 이슈를 다시 읽고 그 내용대로 진행한다. 기다리는 결정이 남았으면 그 cursor로 다시 띄운다.
- `No answer in time. cursor=…`: 답이 없었다. 승인으로 여기지 않는다. 답이 아직 필요하면 그 cursor로 다시 띄운다.
- `The blog cannot be reached for now…`: 스크립트가 계속 시도한다. 할 일이 없다.
- `Stopped: …`: 다시 띄우지 않는다. 이유를 사용자에게 알리고, 웹에서 답한 뒤 콘솔에서 알려 달라고 한다. 키를 대화에 붙여 넣게 하지 않고, 키 값을 읽거나 출력하지 않는다.

## 4. 사용자가 콘솔에서 답했을 때

TaskStop으로 Monitor를 **먼저** 끄고 `record_decision_answer`로 기록한다. 켜 둔 채 기록하면 그 기록이 CONSOLE 이벤트로 돌아와 다시 깨운다. 같은 글에 기다리는 결정이 남았으면 기록이 돌려준 `eventId`를 cursor로 잡고, 남은 이슈를 읽어 아직 PENDING일 때 다시 띄운다.
