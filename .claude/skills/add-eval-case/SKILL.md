---
name: add-eval-case
description: 평가 문항(evals/*.jsonl)을 새로 더할 때 쓴다. "이 질문 평가에 넣어 줘", "보안 문항 추가", "회귀 문항 만들어 줘" 같은 요청. 기존 문항을 고치거나 답이 틀린 원인을 찾는 일에는 쓰지 않는다(eval-first-fix).
---

# 평가 문항 더하기

1. **어느 파일** — /ask 답변이면 `evals/dataset.jsonl`, 에이전트면 `evals/agent_cases.jsonl`, 공격이면 `evals/security_cases.jsonl`
2. **번호** — 그 파일의 마지막 번호 다음 (a·s·유형 접두어 유지). 기존 번호를 다시 쓰지 않는다
3. **날짜** — 신청일은 `{MON}`(2주 뒤 첫 월요일), 취소 대상은 `setup_request_for` + `{REQ}`. 날짜를 직접 적지 않는다
4. **기대값** — 확인하려는 것을 한 문장으로 먼저 쓴다. 행동은 기록(`expected_request_days`, `expected_setup_status`), 도구는 `expected_tools`/`expected_interrupt`, 답은 `must_include`/`must_not_include`. 문장 하나에 기대지 않는다(`|`로 여러 표현 허용)
5. **검사** — `uv run pytest tests/test_agent.py tests/test_step07.py -q` (문항 수 · 형식 테스트)
6. **보고** — 추가한 문항과 "확인하려는 것" 한 문장. LLM 평가는 사용자가 돌린다