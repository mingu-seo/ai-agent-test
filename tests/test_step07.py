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