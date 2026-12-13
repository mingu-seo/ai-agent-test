# app/routers/agent.py — 도구를 쓰는 업무 도우미 API (STEP 05 → STEP 06: 서버가 대화를 기억하고, 신청은 승인을 받는다)
import logging
from typing import Literal

import openai
from fastapi import APIRouter, Depends, HTTPException, status
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field

from app.agent.service import resume_agent, run_agent, stream_agent, stream_resume
from app.guards import looks_like_injection
from app.auth import current_employee

import json
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)
audit = logging.getLogger("audit")
router = APIRouter(prefix="/agent", tags=["agent"])

#EmployeeId = Field(default="E001", pattern=r"^E\d{3}$")  # 로그인이 없어 요청으로 받는다 (STEP 07에서 인증으로 바꾼다)
ThreadId = Field(default="default", pattern=r"^[\w-]{1,40}$")  # 대화방 번호. 화면의 세션 ID를 쓴다


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000, examples=["다음 주 금요일에 연차 하루 신청해 줘"])
    #employee_id: str = EmployeeId
    thread_id: str = ThreadId


class ResumeRequest(BaseModel):
    #employee_id: str = EmployeeId
    thread_id: str = ThreadId
    type: Literal["approve", "edit", "reject"]  # 승인 · 수정 후 승인 · 거절
    args: dict = Field(default_factory=dict)  # edit일 때 바꿀 값. 예: {"days": 1}
    reason: str = Field(default="", max_length=200)  # reject일 때 사유


class AgentStep(BaseModel):
    tool: str
    args: dict
    result: str


class Pending(BaseModel):
    tool: str
    args: dict


class AgentResponse(BaseModel):
    answer: str | None = None
    category: str | None = None
    found_in_rules: bool = False
    sources: list[str] = []
    steps: list[AgentStep]
    pending: Pending | None = None  # 승인을 기다리는 작업. 있으면 /agent/resume으로 결정을 보낸다


def to_response(out: dict) -> AgentResponse:
    steps = [AgentStep(tool=s["tool"], args=s["args"], result=s["result"][:500]) for s in out["steps"]]  # 화면에는 앞부분만
    if out["pending"]:
        logger.info("승인 대기: %s", out["pending"]["tool"])
        return AgentResponse(steps=steps, pending=Pending(**out["pending"]))
    answer = out["answer"]
    logger.info("에이전트 도구 %s → 답변 근거 %s", [s["tool"] for s in out["steps"]], answer.sources)
    return AgentResponse(answer=answer.answer, category=answer.category, found_in_rules=answer.found_in_rules,
                         sources=answer.sources, steps=steps)

def error_detail(e: Exception) -> tuple[int, str]:
    """에이전트 실행 오류를 (HTTP 상태, 안내 문장)으로 바꾼다. 일반 응답과 스트리밍이 함께 쓴다."""
    if isinstance(e, GraphRecursionError):  # 도구를 너무 많이 불렀다 (AGENT_MAX_STEPS)
        logger.warning("에이전트가 단계 상한에 걸렸다")
        return status.HTTP_503_SERVICE_UNAVAILABLE, "질문을 처리하지 못했다. 질문을 나눠서 다시 물어야 한다"
    if isinstance(e, (openai.APIError, ConnectionError)):  # STEP 07: ConnectionError = 로컬 모델 서버가 꺼져 있다
        logger.exception("에이전트 실행 실패")
        return status.HTTP_503_SERVICE_UNAVAILABLE, "LLM 호출에 실패했다. 잠시 후 다시 시도해야 한다"
    raise e

async def guarded(coro):
    """에이전트 실행 오류를 HTTP 오류로 바꾼다 (/agent와 /agent/resume이 함께 쓴다)."""
    try:
        return await coro
    except (GraphRecursionError, openai.APIError, ConnectionError) as e:
        code, detail = error_detail(e)
        raise HTTPException(status_code=code, detail=detail) from e


@router.post("", response_model=AgentResponse)
async def agent(req: AgentRequest, employee_id: str = Depends(current_employee)):
    if looks_like_injection(req.question):
        logger.warning("프롬프트 인젝션 의심 입력")
    out = await guarded(run_agent(req.question, employee_id, req.thread_id))
    return to_response(out)


@router.post("/resume", response_model=AgentResponse)
async def resume(req: ResumeRequest, employee_id: str = Depends(current_employee)):
    decision = {"type": req.type, "args": req.args, "reason": req.reason}
    try:
        out = await guarded(resume_agent(decision, employee_id, req.thread_id))
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    audit.info("직원 %s 결정 %s %s", employee_id, req.type, req.args or "")
    return to_response(out)

# app/routers/agent.py — 파일 끝에 추가
# ── STEP 07 6장: 스트리밍 — 진행 상황을 바로바로 보낸다 (Server-Sent Events) ─────
def sse(event: dict) -> str:
    """사건 하나를 SSE 형식의 글로 바꾼다. 'data: ...' 한 줄 + 빈 줄 하나가 사건 하나다."""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


async def event_stream(events):
    try:
        async for event in events:
            if event["type"] == "done":
                event = {"type": "done", **to_response(event).model_dump()}
            yield sse(event)
    except (GraphRecursionError, openai.APIError, ConnectionError) as e:  # 응답이 이미 시작됐으므로 상태 코드 대신 사건으로 알린다
        _, detail = error_detail(e)
        yield sse({"type": "error", "detail": detail})


STREAM_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}  # 중간 프록시가 모아 두지 말고 바로 넘기게


@router.post("/stream")
async def agent_stream(req: AgentRequest, employee_id: str = Depends(current_employee)):
    if looks_like_injection(req.question):
        logger.warning("프롬프트 인젝션 의심 입력 (%s)", employee_id)
    events = stream_agent(req.question, employee_id, req.thread_id)
    return StreamingResponse(event_stream(events), media_type="text/event-stream", headers=STREAM_HEADERS)


@router.post("/resume/stream")
async def resume_stream(req: ResumeRequest, employee_id: str = Depends(current_employee)):
    decision = {"type": req.type, "args": req.args, "reason": req.reason}
    events = stream_resume(decision, employee_id, req.thread_id)
    try:
        first = await anext(events)  # 멈춘 것이 없으면 여기서 LookupError → 응답을 시작하기 전에 409로 돌려준다
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    except (GraphRecursionError, openai.APIError, ConnectionError) as e:
        code, detail = error_detail(e)
        raise HTTPException(status_code=code, detail=detail) from e
    audit.info("직원 %s 결정 %s %s", employee_id, req.type, req.args or "")

    async def chained():
        yield first
        async for event in events:
            yield event

    return StreamingResponse(event_stream(chained()), media_type="text/event-stream", headers=STREAM_HEADERS)