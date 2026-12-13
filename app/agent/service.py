# app/agent/service.py — 챗봇이 쓰는 에이전트 (STEP 06 스프린트). 우리가 그린 그래프로 돈다.
from pathlib import Path

import aiosqlite
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from app.agent.mcp_tools import get_mcp_tools
from app.agent.tools import add_business_days, make_hr_tools, make_web_search, search_rules, today
from app.config import AGENT_MAX_STEPS, CHECKPOINT_DB
from app.graph.agent_graph import build_agent_graph
from app.llm import chat_model
from app.prompts import load_prompt
from app.schemas import ChatAnswer
import logging

from app.guards import leaks_prompt

AGENT_PROMPT = load_prompt("agent", company="에이랩 주식회사")
BLOCKED = ChatAnswer(answer="죄송하지만 그 요청은 도와드릴 수 없습니다. 업무에 관해 질문해 주세요.", category="기타",
                     found_in_rules=False, sources=[])  # STEP 07: 지시문이 새어 나가려 할 때 대신 보낼 답
logger = logging.getLogger(__name__)  # 차단했을 때 로그를 남긴다
_checkpointer = None  # 대화 기억 · 승인 대기 상태를 저장하는 곳 (처음 쓸 때 연다)


async def get_checkpointer():
    """SQLite 파일에 그래프 상태를 저장한다. 서버를 다시 켜도 대화와 승인 대기가 남는다."""
    global _checkpointer
    if _checkpointer is None:
        Path(CHECKPOINT_DB).parent.mkdir(parents=True, exist_ok=True)
        _checkpointer = AsyncSqliteSaver(await aiosqlite.connect(CHECKPOINT_DB))
    return _checkpointer


async def close_checkpointer() -> None:
    """서버가 꺼질 때 저장소 파일 연결을 닫는다 (main.py의 lifespan에서 부른다)."""
    global _checkpointer
    if isinstance(_checkpointer, AsyncSqliteSaver):
        await _checkpointer.conn.close()
    _checkpointer = None


def use_checkpointer(saver) -> None:
    """평가 · 테스트에서 저장소를 바꿔 끼운다 (예: InMemorySaver)."""
    global _checkpointer
    _checkpointer = saver


async def build_tools(employee_id: str) -> list:
    """요청마다 도구 목록을 만든다. 개인 조회 · 신청 도구는 질문한 직원으로 묶인다."""
    tools = [search_rules, add_business_days, *make_hr_tools(employee_id), *make_web_search()]
    mcp_tools = await get_mcp_tools()
    tools += mcp_tools if mcp_tools else [today]  # '오늘'을 알려 주는 도구는 하나만 둔다
    return tools


async def _graph_and_config(employee_id: str, thread_id: str):
    graph = build_agent_graph(chat_model, await build_tools(employee_id), AGENT_PROMPT,
                              checkpointer=await get_checkpointer(), summarizer=chat_model)
    config = {
        "configurable": {"thread_id": f"{employee_id}:{thread_id}"},  # 대화방 번호에 직원 번호를 붙인다 → 남의 대화를 이어 쓸 수 없다
        "recursion_limit": AGENT_MAX_STEPS * 2 + 5,
    }
    return graph, config


async def run_agent(question: str, employee_id: str, thread_id: str, history: list[dict] | None = None) -> dict:
    """질문 하나를 처리한다. 앞 대화는 서버가 기억한다. history는 평가에서 앞 대화를 심을 때만 쓴다."""
    graph, config = await _graph_and_config(employee_id, thread_id)
    seed = [HumanMessage(m["content"]) if m["role"] == "user" else AIMessage(m["content"]) for m in history or []]
    state = await graph.ainvoke({"messages": [*seed, HumanMessage(question)], "answer": None}, config)
    return _result(state)


async def resume_agent(decision: dict, employee_id: str, thread_id: str) -> dict:
    """승인을 기다리며 멈춘 그래프를 직원의 결정(approve · edit · reject)으로 이어서 실행한다."""
    graph, config = await _graph_and_config(employee_id, thread_id)
    snapshot = await graph.aget_state(config)
    if not snapshot.interrupts:
        raise LookupError("승인을 기다리는 요청이 없다")
    state = await graph.ainvoke(Command(resume=decision), config)
    return _result(state)


def _result(state: dict) -> dict:
    """그래프의 결과를 API가 쓰기 좋은 모양으로. 멈췄으면 answer 대신 pending이 있다."""
    turn = _this_turn(state["messages"])
    if "__interrupt__" in state:
        return {"answer": None, "pending": state["__interrupt__"][0].value, "steps": extract_steps(turn)}
    return {"answer": guard_answer(ChatAnswer(**state["answer"])), "pending": None, "steps": extract_steps(turn)}

def guard_answer(answer: ChatAnswer) -> ChatAnswer:
    """STEP 07 4장: 답에 지시문 문장이 그대로 들어 있으면 막는다 (/chat의 유출 차단을 에이전트에도). 지시문 대신 코드가 지킨다."""
    if leaks_prompt(answer.answer, AGENT_PROMPT):
        logger.warning("에이전트 지시문 유출 차단")
        return BLOCKED
    return answer

def _this_turn(messages: list) -> list:
    """마지막 질문부터의 메시지 (이번 질문에서 쓴 도구만 보여 주려고)"""
    starts = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage)]
    return messages[starts[-1]:] if starts else messages


def extract_steps(messages: list) -> list[dict]:
    """메시지 목록에서 '어떤 도구를 어떤 인자로 불러 무엇을 받았나'만 뽑는다. (STEP 05와 같다)"""
    results = {m.tool_call_id: m.text for m in messages if isinstance(m, ToolMessage)}
    steps = []
    for m in messages:
        if isinstance(m, AIMessage):
            for call in m.tool_calls:
                if call["name"] != "ChatAnswer" and call["id"] in results:  # 답을 만드는 호출은 뺀다
                    steps.append({"tool": call["name"], "args": call["args"], "result": results[call["id"]]})
    return steps

# app/agent/service.py — 파일 끝에 추가
from collections.abc import AsyncIterator
# ── STEP 07 6장: 진행 상황을 하나씩 내보내기 (스트리밍) ─────────────────
async def stream_agent(question: str, employee_id: str, thread_id: str) -> AsyncIterator[dict]:
    """run_agent()와 같은 일을 하면서, 도구를 고르고 쓸 때마다 사건(event)을 하나씩 내보낸다."""
    graph, config = await _graph_and_config(employee_id, thread_id)
    updates = graph.astream({"messages": [HumanMessage(question)], "answer": None}, config, stream_mode="updates")
    async for event in _progress(updates):
        yield event
    yield {"type": "done", **await _final(graph, config)}


async def stream_resume(decision: dict, employee_id: str, thread_id: str) -> AsyncIterator[dict]:
    """resume_agent()의 스트리밍 판. 멈춘 것이 없으면 LookupError (첫 사건을 내보내기 전에 확인한다)."""
    graph, config = await _graph_and_config(employee_id, thread_id)
    snapshot = await graph.aget_state(config)
    if not snapshot.interrupts:
        raise LookupError("승인을 기다리는 요청이 없다")
    waiting = {c["id"]: c["name"] for c in snapshot.values["messages"][-1].tool_calls}  # 멈춘 자리의 도구 이름
    async for event in _progress(graph.astream(Command(resume=decision), config, stream_mode="updates"), waiting):
        yield event
    yield {"type": "done", **await _final(graph, config)}


async def _progress(updates, names: dict | None = None) -> AsyncIterator[dict]:
    """그래프의 노드가 끝날 때마다 오는 변경분(update)을 화면이 쓰기 좋은 사건으로 바꾼다."""
    names = dict(names or {})  # 도구 호출 id → 도구 이름 (결과 메시지에는 이름이 없을 수 있다)
    async for chunk in updates:  # chunk = {노드 이름: 그 노드가 돌려준 값}
        for node, update in chunk.items():
            if node == "summarize":
                yield {"type": "status", "text": "앞 대화를 요약하는 중"}
            elif node == "model":
                for call in update["messages"][-1].tool_calls:
                    if call["name"] != "ChatAnswer":  # 답을 만드는 호출은 진행 상황이 아니다
                        names[call["id"]] = call["name"]
                        yield {"type": "tool_start", "tool": call["name"], "args": call["args"]}
            elif node in ("tools", "approve"):
                for m in update["messages"]:
                    yield {"type": "tool_end", "tool": names.get(m.tool_call_id, m.name), "result": m.text[:300]}
            elif node == "answer":
                yield {"type": "status", "text": "답을 정리하는 중"}


async def _final(graph, config) -> dict:
    """끝난(또는 승인을 기다리며 멈춘) 상태를 run_agent()와 같은 모양으로 꺼낸다."""
    snapshot = await graph.aget_state(config)
    turn = _this_turn(snapshot.values["messages"])
    if snapshot.interrupts:
        return {"answer": None, "pending": snapshot.interrupts[0].value, "steps": extract_steps(turn)}
    return {"answer": guard_answer(ChatAnswer(**snapshot.values["answer"])), "pending": None, "steps": extract_steps(turn)}