# app/routers/chat.py
import logging

from fastapi import Depends, APIRouter, HTTPException, Path, status

from app.config import HISTORY_TOKEN_BUDGET, SYSTEM_PROMPT
from app.history import count_messages, trim_by_tokens
from app.conversation import Conversation, ConversationError
from app.llm import LLMError, generate_answer
from app.models import SESSION_ID_PATTERN, ChatRequest, ChatResponse, Message
from app.guards import check_answer, leaks_prompt, looks_like_injection
from app.schemas import ChatAnswer

from app.limits import limit_llm
from app.auth import current_employee

BLOCKED_ANSWER = ChatAnswer(
    answer="죄송하지만 그 요청은 도와드릴 수 없습니다. 사내 규정에 대해 질문해 주세요.",
    category="기타",
    found_in_rules=False,
    sources=[],
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

def owned(employee_id: str, session_id: str) -> str:
    """STEP 07 4장: 화면이 보낸 세션 ID 앞에 직원 번호를 붙인다 → 남의 세션 ID를 알아도 그 대화를 읽을 수 없다"""
    return f"{employee_id}-{session_id}"

def open_conversation(session_id: str) -> Conversation:
    conv = Conversation.load(session_id)
    if len(conv) == 0:
        conv.add("system", SYSTEM_PROMPT)
    return conv


@router.post("", response_model=ChatResponse, dependencies=[Depends(limit_llm)])
async def chat(req: ChatRequest, employee_id: str = Depends(current_employee)):
    logger.info("[%s] 질문 수신 (%d자)", req.session_id, len(req.message))
    # ② chat() 함수 안 — 질문을 받은 직후 ("질문 수신" 로그 바로 다음 줄)
    if looks_like_injection(req.message):
        logger.warning("[%s] 프롬프트 인젝션 의심 입력", req.session_id)
    conv = open_conversation(owned(employee_id, req.session_id))

    try:
        conv.add("user", req.message)
    except ConversationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    to_send = trim_by_tokens(conv.messages, HISTORY_TOKEN_BUDGET)
    logger.info(
        "[%s] 보낼 메시지 %d/%d개, 약 %d토큰",
        req.session_id, len(to_send), len(conv.messages), count_messages(to_send),
    )
    try:
        result, _ = await generate_answer(to_send)
    except LLMError as e:
        logger.exception("[%s] LLM 호출 실패", req.session_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    
    # ③ chat() 함수 안 — generate_answer() 다음, conv.add("assistant", ...) 전
    if leaks_prompt(result.answer, SYSTEM_PROMPT):
        logger.warning("[%s] 시스템 프롬프트 유출 차단", req.session_id)
        result = BLOCKED_ANSWER
    problems = check_answer(result)
    if problems:
        logger.warning("[%s] 답변 점검 경고: %s", req.session_id, problems)

    conv.add("assistant", result.answer)
    conv.save()
    logger.info("[%s] 응답 완료 (누적 질문 %d개)", req.session_id, conv.user_turns)
    return ChatResponse(
        session_id=req.session_id,
        reply=result.answer,
        turns=conv.user_turns,
        category=result.category,
        found_in_rules=result.found_in_rules,
        sources=result.sources,
    )


@router.get("/{session_id}/history", response_model=list[Message])
def history(session_id: str = Path(pattern=SESSION_ID_PATTERN), employee_id: str = Depends(current_employee)):
    conv = Conversation.load(owned(employee_id, session_id))
    return [m for m in conv.messages if m["role"] != "system"]


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def reset(session_id: str = Path(pattern=SESSION_ID_PATTERN), employee_id: str = Depends(current_employee)):
    conv = Conversation(owned(employee_id, session_id))
    conv.save()
    logger.info("[%s] 대화 초기화", session_id)