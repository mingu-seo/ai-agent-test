## 무엇을 바꿨나
<!-- 한두 문장. 관련 이슈가 있으면 #번호 -->

## 왜 바꿨나
<!-- 실패한 평가 문항, 버그, 요청 등 -->

## 확인한 것
- [ ] `uv run pytest tests/test_agent.py tests/test_graph.py tests/test_hybrid.py tests/test_rag.py tests/test_graders.py tests/test_step07.py` 통과
- [ ] 프롬프트 · 도구 · 검색을 바꿨다면 평가를 돌렸다 (`evals.agent_eval`, 필요하면 `--cases evals/security_cases.jsonl`)
- [ ] 점수가 바뀌었다면 README 점수표를 고쳤다
- [ ] `.env`, `data/hr.db`, `data/checkpoints.db`, 키 · 비밀번호가 커밋에 없다

## 점수 (평가를 돌렸다면)
| | 바꾸기 전 | 바꾼 뒤 |
|---|---|---|
| 에이전트 모두 |  |  |
| 보안 문항 |  |  |

## 리뷰어에게
<!-- 특히 봐 줬으면 하는 곳, 고민한 다른 방법 -->