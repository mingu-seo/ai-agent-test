사내 규정 도우미. FastAPI(`app/`) + Streamlit(`ui.py`) + LangGraph 에이전트(`app/graph/`).

## 실행
- 패키지: `uv sync` (Python 3.13, uv만 쓴다. pip 금지)
- 서버: `uv run uvicorn app.main:app --reload` / 화면: `uv run streamlit run ui.py`
- 데이터 준비: `uv run python -m step07.init_data`
- 테스트(LLM 없이): `uv run pytest tests/test_agent.py tests/test_graph.py tests/test_hybrid.py tests/test_rag.py tests/test_graders.py tests/test_step07.py`
- 평가(LLM 비용): `uv run python -m evals.agent_eval --runs 1`, 보안: `--cases evals/security_cases.jsonl --gate 1.0`

## 구조 (바깥 → 안)
- `app/routers/` HTTP만 다룬다 (요청 · 응답 모양, 인증, 오류 → 상태 코드)
- `app/agent/service.py` 그래프를 만들고 돌린다 (체크포인터, 스트리밍)
- `app/graph/` · `app/agent/tools.py` · `app/rag/` 에이전트 · 도구 · 검색. **fastapi · streamlit을 import하지 않는다** (`tests/test_step07.py::test_inner_layers_do_not_import_web`)
- `app/llm.py` 모델 호출은 여기에만. 모델은 `LLM_PROVIDER`로 고른다
- `prompts/*.md` 프롬프트는 코드 밖에 둔다

## 규칙
- 설정은 `app/config.py` + `.env`. 새 설정을 더하면 `.env.example`과 README 설정 표도 고친다
- 개인 데이터 도구는 `make_hr_tools(employee_id)` 안에 만든다 (직원 번호는 클로저로, LLM이 정하지 않는다)
- 되돌릴 수 없는 일을 하는 도구는 `app/graph/agent_graph.py`의 `RISKY_TOOLS`에 넣는다 (사람 승인)
- 새 기능에는 가짜 LLM 테스트(`tests/test_agent.py`의 `ScriptedModel`)와 평가 문항을 함께 더한다
- `.env`, `data/hr.db`, `data/checkpoints.db`는 커밋하지 않는다
- 답변 · 주석 · 커밋 메시지는 한국어