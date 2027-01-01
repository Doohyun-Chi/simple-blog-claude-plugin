---
name: worklog
description: 블로그 설계 글(아키텍처 글)의 작업을 시작하거나 마칠 때 작업 시간과 토큰을 Worklog에 기록한다.
---

# worklog

설계 글에 딸린 작업을 에이전트마다 자기 것만 기록한다. 서브에이전트는 기록하지 않는다. 그 호출은 띄운 세션의 숫자에 들어간다.

## 1. 시작할 때

- `open_worklog`로 `worklogId`를 받는다. 이미 열린 것이 있으면 그것이 온다.
- `date +%Y-%m-%dT%H:%M:%S%z`의 값을 첫 `since`로 삼는다.

## 2. 한 덩어리를 마칠 때

작업 한 덩어리가 끝났을 때, 사람의 답을 기다리기 직전, `/clear`하기 전에 기록한다. 스크립트는 다른 도구와 동시에 부르지 않는다.

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_usage.py" --since '{since}'
```

- 출력한 JSON의 모든 필드를 그대로 `record_work`(`kind`: `AGENT`)에 넣고, `stage`, `summary`, `agentName`, `refs`만 직접 쓴다. 숫자를 고치거나 더하지 않는다.
- 저장되면 출력의 `endedDate`가 다음 `since`다. 기억나지 않으면 `read_worklog`에서 자기 `agentName`으로 된 마지막 AGENT 항목의 `endedDate`를 쓴다. 그 값은 오프셋 없는 한국 시간이므로 끝에 `+09:00`을 붙인다.
- `Note: nothing happened from A to B.`가 나오고 그동안 사람의 결정, 승인, 확인, 리뷰를 기다렸으면 한 번에 기록하지 않는다. `--until 'A'`로 앞부분을, `--since 'B'`로 뒷부분을 따로 기록한다. 한 항목으로 덮으면 블로그가 그 기다림을 찾지 못한다. 오래 도는 도구를 기다린 것이면 나누지 않는다.
- `record_work`가 겹친다고 거절하면 이미 저장됐을 수 있다. `read_worklog`로 확인한다.
- `Nothing to record: …`가 나오거나 스크립트를 실행할 수 없으면 숫자를 지어내지 않는다. 이유를 사용자에게 알리고 어떻게 할지 묻는다. 나눈 앞부분에 모델 호출이 없다는 이유면 그 부분만 건너뛴다.

## 3. 사람의 작업

사람이 무엇을 언제 했는지 직접 말했을 때만 `kind`: `HUMAN`으로 기록한다. 시간을 추측하지 않는다. `sessionId`, `activeSeconds`, `usage`는 넣지 않는다.

## 4. 완료하기 전에

1. 자기 작업 중 기록하지 않은 것을 기록한다.
2. `read_worklog`와 `list_decision_issues`(`pending`)를 읽고, 답을 기다리는 결정과 아직 기록되지 않은 작업, 비어 있는 시간(`gaps`)을 사용자에게 알린다.
3. 사용자가 완료하라고 말했을 때만 `complete_worklog`를 부른다. 완료하면 되돌리거나 더 기록할 수 없다. 이유를 아는 `gaps`만 `gapReasons`로 넘기고, 모르는 것은 비워 둔다.
