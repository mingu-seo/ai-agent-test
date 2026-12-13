# ui.py
import uuid
import os
import requests
import streamlit as st
import json

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="사내 규정 도우미", page_icon="💬")
st.title("💬 사내 규정 도우미")

# ① 브라우저 탭마다 고유한 세션 ID (URL 파라미터로 유지)
if "session_id" not in st.session_state:
    # URL에 ?session_id=... 가 있으면 그것을 쓰고, 없으면 새로 만든다
    st.session_state.session_id = st.query_params.get("session_id") or uuid.uuid4().hex[:8]

session_id = st.session_state.session_id
st.query_params["session_id"] = session_id   # URL에 항상 반영

# ⓪ 로그인 (STEP 07) — 토큰을 받기 전에는 아무것도 보여 주지 않는다
def login_form() -> None:
    with st.form("login"):
        emp = st.text_input("직원 번호", placeholder="E001")
        pw = st.text_input("비밀번호", type="password")
        if st.form_submit_button("로그인"):
            try:
                r = requests.post(f"{API_URL}/auth/login", json={"employee_id": emp, "password": pw}, timeout=10)
            except requests.ConnectionError:
                st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
                return
            if r.status_code == 200:
                st.session_state.auth = r.json()
                st.rerun()
            else:
                st.error("직원 번호나 비밀번호가 틀렸다.")


if "auth" not in st.session_state:
    login_form()
    st.stop()

employee_id = st.session_state.auth["employee_id"]
HEADERS = {"Authorization": f"Bearer {st.session_state.auth['access_token']}"}  # 모든 요청에 붙인다


def check_login(r: requests.Response) -> None:
    """토큰이 만료됐으면 로그인 화면으로 돌아간다."""
    if r.status_code == 401:
        st.session_state.pop("auth", None)
        st.warning("로그인이 만료됐다. 다시 로그인해야 한다.")
        st.rerun()

# ② 사이드바: 세션 정보와 초기화
with st.sidebar:
    mode = st.radio("모드", ["업무 도우미 (/agent)", "규정 검색 (/ask)", "자유 대화 (/chat)"])
    #employee_id = st.selectbox("직원", ["E001", "E002", "E003"])  # STEP 05: 로그인 대신 고른다
    st.caption(f"👤 {st.session_state.auth['name']} ({employee_id})")
    follow_up = st.checkbox("앞 대화 이어서 묻기", value=True)  # STEP 04: 끄면 질문 하나씩 따로 검색한다
    st.caption(f"세션 ID: {session_id}")
    if st.button("대화 초기화"):
        requests.delete(f"{API_URL}/chat/{session_id}", timeout=10, headers=HEADERS)
        st.session_state.ask_log = []
        st.session_state.agent_log = []  # STEP 05
        st.session_state.pending = None  # STEP 06
        st.session_state.agent_round = st.session_state.get("agent_round", 0) + 1  # STEP 06: 새 대화방 번호 → 서버 기억도 새로
        st.rerun()
    if st.button("로그아웃"):
        st.session_state.clear()
        st.rerun()

import re

def safe_md(text: str) -> str:
    """STEP 07 (OWASP LLM10): LLM이 만든 글을 그대로 그리지 않는다.
    이미지 ..는 열리는 순간 그 주소로 요청이 나가므로 지우고, 링크는 주소가 보이는 글로 바꾼다."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "[이미지 제거됨]", text)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)

def show_badge(data: dict) -> None:
    """분류와 근거 조항을 답변 아래에 작게 보여 준다."""
    if data["found_in_rules"]:
        badge = "📘 근거: " + ", ".join(data["sources"])
    else:
        badge = "❔ 규정에서 찾지 못함"
    st.caption(f"분류: {data['category']} · {badge}")


def show_contexts(contexts: list[dict]) -> None:
    """검색으로 찾은 조항을 접힌 상자에 보여 준다."""
    with st.expander(f"검색된 조항 {len(contexts)}개"):
        for c in contexts:
            score = f" · 리랭커 점수 {c['rerank_score']:.3f}" if c.get("rerank_score") is not None else ""
            st.markdown(f"**{c['article']} ({c['title']})**{score}")
            st.caption(c["text"])

def show_search_query(question: str, data: dict) -> None:
    """검색에 쓴 질문이 원래 질문과 다르면 보여 준다 (앞 대화를 보고 다시 쓴 질문)."""
    if data["search_query"] != question:
        st.caption(f"🔎 검색한 질문: {data['search_query']}")


def ask_history() -> list[dict]:
    """최근 질문 3개와 답을 /ask의 history 모양으로 만든다."""
    turns = []
    for item in st.session_state.ask_log[-3:]:
        turns.append({"role": "user", "content": item["question"]})
        turns.append({"role": "assistant", "content": item["data"]["answer"]})
    return turns

def show_steps(steps: list[dict]) -> None:
    """에이전트가 쓴 도구를 순서대로 보여 준다."""
    if not steps:
        st.caption("🧰 도구를 쓰지 않고 답했다")
        return
    with st.expander(f"🧰 도구 {len(steps)}번 사용: " + " → ".join(s["tool"] for s in steps)):
        for i, s in enumerate(steps, 1):
            st.markdown(f"**{i}. {s['tool']}** `{s['args']}`")
            st.caption(s["result"])

def agent_thread() -> str:
    """서버가 기억하는 대화방 번호. '대화 초기화'를 누를 때마다 바뀐다 (STEP 06)"""
    return f"{session_id}-{st.session_state.get('agent_round', 0)}"


def call_agent(path: str, payload: dict) -> dict | None:
    """/agent/stream 또는 /agent/resume/stream을 부르고, 진행 상황을 상자에 바로바로 보여 준다 (STEP 07)."""
    try:
        with st.status("도구를 골라 처리하는 중...", expanded=True) as box:
            with requests.post(f"{API_URL}{path}", json=payload, headers=HEADERS, stream=True, timeout=180) as r:
                check_login(r)
                if r.status_code != 200:
                    box.update(label="실패", state="error")
                    st.error(f"오류({r.status_code}): {r.json().get('detail')}")
                    return None
                for line in r.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data: "):
                        continue  # 사건 사이의 빈 줄
                    event = json.loads(line[6:])
                    if event["type"] == "tool_start":
                        st.write(f"🔧 {event['tool']} 실행 중 `{event['args']}`")
                    elif event["type"] == "tool_end":
                        st.write(f"✅ {event['tool']} 완료")
                    elif event["type"] == "status":
                        st.write(f"⏳ {event['text']}")
                    elif event["type"] == "error":
                        box.update(label="실패", state="error")
                        st.error(event["detail"])
                        return None
                    elif event["type"] == "done":
                        box.update(label="승인 대기" if event["pending"] else "완료", state="complete", expanded=False)
                        return event
    except requests.ConnectionError:
        st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
    return None


def record(question: str, data: dict) -> None:
    """응답을 화면 기록에 남긴다. 승인 대기면 기록 대신 pending에 둔다."""
    if data["pending"]:
        st.session_state.pending = {"question": question, "data": data}
    else:
        st.session_state.agent_log.append({"question": question, "data": data})


def approval_card(pending: dict) -> dict | None:
    """승인을 기다리는 작업을 보여 주고, 누른 버튼에 맞는 결정을 돌려준다."""
    args = pending["args"]
    st.warning(f"⏸ 승인이 필요합니다: **{pending['tool']}**")
    if pending["tool"] == "submit_leave_request":
        st.markdown(f"- 시작일: {args.get('start')}\n- 일수: {args.get('days')}일\n- 사유: {args.get('reason')}")
        days = st.number_input("일수 고치기", min_value=0.5, max_value=30.0, step=0.5, value=float(args.get("days", 1)))
        edit_args = {"days": days}
    else:  # STEP 07: 승인할 도구가 늘었다 (cancel_leave_request) — 고칠 값이 없는 도구는 인자만 보여 준다
        st.markdown("\n".join(f"- {k}: {v}" for k, v in args.items()))
        edit_args = None
    reason = st.text_input("거절 사유")
    approve, edit, reject = st.columns(3)
    if approve.button("✅ 승인"):
        return {"type": "approve"}
    if edit_args and edit.button("✏️ 고쳐서 승인"):
        return {"type": "edit", "args": edit_args}
    if reject.button("❌ 거절"):
        return {"type": "reject", "reason": reason}
    return None

# ③-1 업무 도우미 모드 (STEP 05 → 06) — 앞 대화는 서버가 기억한다. 신청은 승인 카드에서 결정한다
if mode.startswith("업무 도우미"):
    st.session_state.setdefault("agent_log", [])
    st.session_state.setdefault("pending", None)
    if st.session_state.get("agent_employee") != employee_id:  # 직원을 바꾸면 앞 직원의 화면 기록을 비운다
        st.session_state.agent_log = []
        st.session_state.pending = None
        st.session_state.agent_employee = employee_id
    for item in st.session_state.agent_log:
        with st.chat_message("user"):
            st.markdown(item["question"])
        with st.chat_message("assistant"):
            st.markdown(safe_md(item["data"]["answer"]))
            show_badge(item["data"])
            show_steps(item["data"]["steps"])

    if pending := st.session_state.pending:  # 승인 대기 중: 새 질문 대신 결정부터 받는다
        with st.chat_message("user"):
            st.markdown(pending["question"])
        with st.chat_message("assistant"):
            if decision := approval_card(pending["data"]["pending"]):
                payload = {"employee_id": employee_id, "thread_id": agent_thread(), **decision}
                if data := call_agent("/agent/resume/stream", payload):
                    st.session_state.pending = None
                    record(pending["question"], data)
                    st.rerun()
        st.stop()

    if question := st.chat_input("무엇을 도와드릴까요?"):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            payload = {"question": question, "employee_id": employee_id, "thread_id": agent_thread()}  # history를 보내지 않는다
            if data := call_agent("/agent/stream", payload):
                record(question, data)
                st.rerun()
    st.stop()

# ③ 규정 검색 모드 — /ask는 대화를 기억하지 않으므로 화면 기록은 session_state에 둔다
if mode.startswith("규정 검색"):
    if "ask_log" not in st.session_state:
        st.session_state.ask_log = []
    for item in st.session_state.ask_log:
        with st.chat_message("user"):
            st.markdown(item["question"])
        with st.chat_message("assistant"):
            st.markdown(safe_md(item["data"]["answer"]))
            show_badge(item["data"])
            show_contexts(item["data"]["contexts"])

    if question := st.chat_input("규정에 대해 질문하세요"):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            payload = {"question": question, "history": ask_history() if follow_up else []}
            try:
                with st.spinner("규정을 찾아 답변을 만드는 중..."):
                    r = requests.post(f"{API_URL}/ask", json=payload, timeout=120, headers=HEADERS)
            except requests.ConnectionError:
                st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
                st.stop()
            if r.status_code == 200:
                data = r.json()
                show_search_query(question, data)
                st.markdown(safe_md(data["answer"]))
                show_badge(data)
                show_contexts(data["contexts"])
                st.session_state.ask_log.append({"question": question, "data": data})
            else:
                st.error(f"오류({r.status_code}): {r.json().get('detail')}")
    st.stop()


# ③ 대화 기록은 서버에서 받아온다
try:
    history = requests.get(f"{API_URL}/chat/{session_id}/history", timeout=10, headers=HEADERS).json()
except requests.ConnectionError:
    st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
    st.stop()

for m in history:
    with st.chat_message(m["role"]):
        st.markdown(safe_md(m["content"]))

# ④ 새 질문은 서버에 보낸다
if question := st.chat_input("질문을 입력하세요"):
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("답변을 만드는 중..."):
            r = requests.post(
                f"{API_URL}/chat",
                json={"session_id": session_id, "message": question},
                timeout=120,
                headers=HEADERS
            )
        if r.status_code == 200:
            data = r.json()
            st.markdown(safe_md(data["reply"]))
            show_badge(data)
        else:
            st.error(f"오류({r.status_code}): {r.json().get('detail')}")