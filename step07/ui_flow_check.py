# step07/ui_flow_check.py — 6장: 서버 없이 화면만 띄워 로그인 → 질문 → 승인 카드 → 고쳐서 승인 흐름을 끝까지 돌려 본다
# 진짜 서버 대신 requests.post를 가짜로 바꿔 /auth/login · /agent/stream · /agent/resume/stream 응답을 흉내 낸다 (Streamlit AppTest)
import json
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

calls = []  # 화면이 서버에 보낸 요청 (주소, 본문)


class FakeResponse:
    """requests.post(...)가 돌려주는 응답 흉내. with 문 · status_code · json() · iter_lines()만 있으면 된다."""

    def __init__(self, status_code=200, body=None, events=None):
        self.status_code = status_code
        self._body = body or {}
        self._events = events or []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def json(self):
        return self._body

    def iter_lines(self, decode_unicode=True):
        for e in self._events:  # SSE 모양: 'data: {...}' 한 줄 + 빈 줄
            yield "data: " + json.dumps(e, ensure_ascii=False)
            yield ""


ANSWER = {"answer": "", "category": "연차", "found_in_rules": False, "sources": [], "steps": []}


def fake_post(url, json=None, **kwargs):
    calls.append((url.split("8000")[-1], json))
    if url.endswith("/auth/login"):
        return FakeResponse(body={"access_token": "test", "employee_id": json["employee_id"], "name": "김하나"})
    if url.endswith("/agent/stream"):  # 신청 도구를 부르려다 승인 대기로 멈춘다
        args = {"start": "2026-12-28", "days": 2, "reason": "개인 사정"}
        return FakeResponse(events=[
            {"type": "tool_start", "tool": "submit_leave_request", "args": args},
            {"type": "done", **ANSWER, "pending": {"tool": "submit_leave_request", "args": args}},
        ])
    if url.endswith("/agent/resume/stream"):  # 고친 값으로 재개 → 도구 실행 → 답
        days = json.get("args", {}).get("days")
        result = f"연차 신청 완료 — 신청 번호 7 (2026-12-28부터 {days:g}일)"
        return FakeResponse(events=[
            {"type": "tool_end", "tool": "submit_leave_request", "result": result},
            {"type": "status", "text": "답을 정리하는 중"},
            {"type": "done", **ANSWER, "answer": f"2026-12-28부터 {days:g}일 연차를 신청했습니다.", "pending": None,
             "steps": [{"tool": "submit_leave_request", "args": json.get("args"), "result": result}]},
        ])
    raise AssertionError(f"예상하지 못한 요청: {url}")


with patch("requests.post", side_effect=fake_post):
    at = AppTest.from_file("../ui.py", default_timeout=20)  # 이 파일(step07/) 기준 경로
    at.run()

    # ① 로그인
    at.text_input[0].set_value("E001")
    at.text_input[1].set_value("alab1234")
    at.button[0].click().run()  # 폼의 '로그인' 버튼
    print("① 로그인:", at.session_state["auth"]["employee_id"])

    # ② 질문 (업무 도우미 모드가 기본)
    at.chat_input[0].set_value("12월 28일부터 연차 2일 신청해 줘. 사유는 개인 사정").run()
    print("② 승인 대기:", at.session_state["pending"]["data"]["pending"]["tool"])

    # ③ 승인 카드: 일수를 1로 고치고 '고쳐서 승인'
    print("③ 승인 카드:", at.warning[0].value)
    at.number_input[0].set_value(1.0)
    next(b for b in at.button if b.label == "✏️ 고쳐서 승인").click().run()

    # ④ 결과
    print("④ 재개 요청 본문:", calls[-1][1])
    print("   화면에 그려진 답:", [m.value for m in at.markdown if "신청했습니다" in m.value])
    print("   승인 대기 남음:", at.session_state["pending"])
    print("   예외:", [e.value for e in at.exception] or "없음")