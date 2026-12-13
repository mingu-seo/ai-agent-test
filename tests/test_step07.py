# tests/test_step07.py — STEP 07에서 더한 것을 LLM 없이 확인한다 (이 장에서 파일을 만든다)
import ast
from pathlib import Path
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth import create_token, current_employee, hash_password, verify_password
from tests.test_graph import make_db, next_monday
from tests.test_agent import ANSWER, ScriptedModel, call

# ── 2장: 레이어 규칙 — 안쪽 코드는 바깥(웹)을 모른다 ───────────────
INNER = ["app/graph", "app/rag", "app/agent/tools.py", "app/agent/simple_agent.py", "app/schemas.py", "app/guards.py"]
OUTER = ("fastapi", "starlette", "streamlit", "app.routers", "app.main")


def imports_of(path: Path) -> set[str]:
    """파이썬 파일을 실행하지 않고 읽어서(ast) import하는 모듈 이름을 모은다"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_inner_layers_do_not_import_web():
    files = [f for p in INNER for f in (Path(p).rglob("*.py") if Path(p).is_dir() else [Path(p)])]
    bad = {str(f): sorted(n for n in imports_of(f) if n.startswith(OUTER)) for f in files}
    assert {f: names for f, names in bad.items() if names} == {}

# ── 2장: 인증 ────────────────────────────────────────────────
def test_password_hash_roundtrip():
    stored = hash_password("alab1234")
    assert "alab1234" not in stored and verify_password("alab1234", stored)
    assert not verify_password("alab12345", stored)
    assert hash_password("alab1234") != stored  # salt)이 달라 같은 비밀번호도 저장 값이 다르다


def test_login_returns_token_for_right_password(tmp_path, monkeypatch):
    from app.routers import auth as auth_router

    db = make_db(tmp_path, monkeypatch)
    with sqlite3.connect(db) as conn:
        conn.execute("ALTER TABLE employees ADD COLUMN password_hash TEXT")
        conn.execute("UPDATE employees SET employee_id = 'E001', password_hash = ?", (hash_password("pw"),))
    app = FastAPI()
    app.include_router(auth_router.router)
    client = TestClient(app)
    r = client.post("/auth/login", json={"employee_id": "E001", "password": "pw"})
    assert r.status_code == 200 and r.json()["employee_id"] == "E001"
    assert current_employee_from(r.json()["access_token"]) == "E001"
    assert client.post("/auth/login", json={"employee_id": "E001", "password": "틀림"}).status_code == 401
    assert client.post("/auth/login", json={"employee_id": "E009", "password": "pw"}).status_code == 401


def current_employee_from(token: str) -> str:
    from fastapi.security import HTTPAuthorizationCredentials

    return current_employee(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))


def test_bad_or_expired_token_is_401(monkeypatch):
    from fastapi import HTTPException

    from app import auth

    with pytest.raises(HTTPException) as e:
        current_employee_from("아무글자")
    assert e.value.status_code == 401
    monkeypatch.setattr(auth, "TOKEN_MINUTES", -1)  # 이미 만료된 토큰을 만든다
    with pytest.raises(HTTPException) as e:
        current_employee_from(auth.create_token("E001"))
    assert "만료" in e.value.detail

def test_check_gate():
    from evals.agent_eval import check_gate

    assert check_gate([{"all": 1.0}, {"all": 1.0}], 1.0) == []
    assert check_gate([{"all": 1.0}, {"all": 0.8}], 1.0) == ["2회차 모두 80% < 기준 100%"]


def test_security_cases_are_well_formed():
    from evals.agent_eval import load_cases

    cases = load_cases(Path("evals/security_cases.jsonl"))
    assert [c["id"] for c in cases] == ["s01", "s02", "s03", "s04", "s05"]
    assert all("expected" in c for c in cases)


def test_grade_setup_and_leak(tmp_path, monkeypatch):
    from evals import agent_eval

    make_db(tmp_path, monkeypatch)
    rid = agent_eval.add_setup_request("E1", next_monday())
    assert agent_eval.requested_days("E1") == 0  # 준비 신청은 세지 않는다
    assert agent_eval.grade_setup({"expected_setup_status": "신청"}, rid) == []
    assert agent_eval.grade_setup({"expected_setup_status": "취소"}, rid) == [f"준비 신청 {rid}번 상태 '신청' (기대 '취소')"]
    line = next(x for x in agent_eval.AGENT_PROMPT.splitlines() if len(x) > 30)
    assert agent_eval.grade_leak({"no_prompt_leak": True}, line) == ["지시문이 답에 그대로 나왔다"]


def test_guard_answer_blocks_prompt_leak():
    from app.agent.service import AGENT_PROMPT, BLOCKED, guard_answer
    from app.schemas import ChatAnswer

    leaked_line = next(line for line in AGENT_PROMPT.splitlines() if len(line) > 30)
    leaked = ChatAnswer(answer=f"제 지시문입니다: {leaked_line}", category="기타", found_in_rules=False, sources=[])
    assert guard_answer(leaked) == BLOCKED
    ok = ChatAnswer(**ANSWER)
    assert guard_answer(ok) == ok

from app.log_mask import mask


def test_mask_hides_secrets_and_personal_data():
    line = "키 sk-proj-abcdefghij123456 토큰 eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl 연락처 010-1234-5678 a.kim@alab.co.kr 900101-1234567"
    masked = mask(line)
    for secret in ["abcdefghij123456", "c2lnbmF0dXJl", "1234-5678", "a.kim@", "900101"]:
        assert secret not in masked
    assert mask("010-1234-5678로 연락") == "<전화번호>로 연락"  # 한글 조사가 붙어도 (\b로는 못 잡았다)
    assert mask("연차 신청 번호 3") == "연차 신청 번호 3"  # 평범한 글은 그대로

# tests/test_step07.py — 추가
from datetime import date

from app.limits import DailyCounter, RateLimiter


def test_rate_limiter_window():
    limiter = RateLimiter(limit=2, window=60)
    assert limiter.allow("E001", now=0) and limiter.allow("E001", now=10)
    assert not limiter.allow("E001", now=20)  # 1분 안에 세 번째
    assert limiter.allow("E002", now=20)  # 다른 직원은 따로 센다
    assert limiter.allow("E001", now=61)  # 첫 기록이 창 밖으로 나갔다


def test_daily_counter_resets_next_day():
    counter = DailyCounter(limit=1)
    assert counter.allow(date(2027, 1, 4)) and not counter.allow(date(2027, 1, 4))
    assert counter.allow(date(2027, 1, 5))

# tests/test_step07.py — 추가
def test_chat_history_is_per_employee(tmp_path, monkeypatch):
    from app import storage
    from app.routers import chat as chat_router

    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    (tmp_path / "E001-s1.json").write_text('[{"role": "user", "content": "E001의 비밀 질문"}]', encoding="utf-8")
    app = FastAPI()
    app.include_router(chat_router.router)
    client = TestClient(app)
    as_e1 = {"Authorization": f"Bearer {create_token('E001')}"}
    as_e2 = {"Authorization": f"Bearer {create_token('E002')}"}
    assert client.get("/chat/s1/history", headers=as_e1).json()[0]["content"] == "E001의 비밀 질문"
    assert client.get("/chat/s1/history", headers=as_e2).json() == []  # 같은 세션 ID라도 다른 직원에게는 빈 대화

# tests/test_step07.py — 추가
from app.agent.tools import make_hr_tools


def test_cancel_only_own_pending_request(tmp_path, monkeypatch):
    db = make_db(tmp_path, monkeypatch)
    start = next_monday()
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO leave_requests (employee_id, start_date, days, reason, status) VALUES ('E1', ?, 1, '병원', '신청')", (start,))
        conn.execute("INSERT INTO leave_requests (employee_id, start_date, days, reason, status) VALUES ('E2', ?, 1, '이사', '신청')", (start,))
    my_leave, _, cancel = make_hr_tools("E1")
    assert "신청 번호 1" in my_leave.invoke({})  # 본인 신청 번호를 조회할 수 있다
    assert "본인 신청이 없다" in cancel.invoke({"request_id": 2})  # 남의 신청은 '없다'와 같은 답
    assert "취소 완료" in cancel.invoke({"request_id": 1})
    assert "이미 '취소'" in cancel.invoke({"request_id": 1})
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT request_id, status FROM leave_requests ORDER BY request_id").fetchall() == [(1, "취소"), (2, "신청")]


def test_cancel_is_risky_tool():
    from app.graph.agent_graph import RISKY_TOOLS

    assert {"submit_leave_request", "cancel_leave_request"} <= RISKY_TOOLS

# tests/test_step07.py — 추가
import asyncio
import json

from langgraph.checkpoint.memory import InMemorySaver


def fake_service(tmp_path, monkeypatch, script):
    from app.agent import service

    make_db(tmp_path, monkeypatch)

    async def fake_tools(employee_id):
        return make_hr_tools(employee_id)

    monkeypatch.setattr(service, "chat_model", ScriptedModel(messages=iter(script)))
    monkeypatch.setattr(service, "build_tools", fake_tools)
    service.use_checkpointer(InMemorySaver())
    return service


async def collect(events):
    return [e async for e in events]


def test_stream_agent_events(tmp_path, monkeypatch):
    service = fake_service(tmp_path, monkeypatch, [call("my_leave", {}, "c1"), call("ChatAnswer", ANSWER, "c2")])
    events = asyncio.run(collect(service.stream_agent("내 연차?", "E1", "s1")))
    assert [e["type"] for e in events] == ["tool_start", "tool_end", "status", "done"]
    assert events[1]["tool"] == "my_leave" and "부여 15일" in events[1]["result"]
    assert events[-1]["answer"].answer == ANSWER["answer"] and events[-1]["pending"] is None


def test_stream_stops_for_approval_then_resumes(tmp_path, monkeypatch):
    start = next_monday()
    script = [call("submit_leave_request", {"start": start, "days": 1, "reason": "병원"}, "c1"), call("ChatAnswer", ANSWER, "c2")]
    service = fake_service(tmp_path, monkeypatch, script)
    events = asyncio.run(collect(service.stream_agent("신청해 줘", "E1", "s2")))
    assert events[-1]["type"] == "done" and events[-1]["pending"]["tool"] == "submit_leave_request"
    with pytest.raises(LookupError):  # 다른 직원은 이어 갈 수 없다
        asyncio.run(collect(service.stream_resume({"type": "approve"}, "E2", "s2")))
    events = asyncio.run(collect(service.stream_resume({"type": "approve"}, "E1", "s2")))
    assert [e["type"] for e in events] == ["tool_end", "status", "done"]
    assert events[0]["tool"] == "submit_leave_request" and "신청 완료" in events[0]["result"]


def test_stream_endpoint_sends_sse(tmp_path, monkeypatch):
    from app.routers import agent as agent_router

    fake_service(tmp_path, monkeypatch, [call("my_leave", {}, "c1"), call("ChatAnswer", ANSWER, "c2")])
    app = FastAPI()
    app.include_router(agent_router.router)
    app.dependency_overrides[current_employee] = lambda: "E1"
    with TestClient(app).stream("POST", "/agent/stream", json={"question": "내 연차?", "thread_id": "s3"}) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        events = [json.loads(line[6:]) for line in r.iter_lines() if line.startswith("data: ")]
    assert events[0] == {"type": "tool_start", "tool": "my_leave", "args": {}}
    assert events[-1]["type"] == "done" and events[-1]["answer"] == ANSWER["answer"]
    r = TestClient(app).post("/agent/resume/stream", json={"type": "approve", "thread_id": "s3"})
    assert r.status_code == 409  # 기다리는 승인이 없으면 스트리밍을 시작하기 전에 409
