# app/llm.py
import logging

import openai
from langchain_openai import ChatOpenAI
from app.config import COMPAT_API_KEY, COMPAT_BASE_URL, COMPAT_MODEL, COMPAT_RPM, MAX_OUTPUT_TOKENS, MODEL_NAME, LLM_PROVIDER, OLLAMA_BASE_URL, OLLAMA_MODEL, REASONING_EFFORT
from pydantic import ValidationError
from app.schemas import ChatAnswer

logger = logging.getLogger(__name__)

def make_chat_model(provider: str = LLM_PROVIDER):
    """설정에 맞는 채팅 모델을 만든다. 나머지 코드는 어떤 모델인지 몰라도 된다."""
    if provider == "ollama":  # 내 PC(또는 사내 서버)에서 도는 모델 — 질문이 밖으로 나가지 않는다
        from langchain_ollama import ChatOllama  # 쓸 때만 불러온다

        return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0, num_predict=MAX_OUTPUT_TOKENS)
    if provider == "openai":
        return ChatOpenAI(
            model=MODEL_NAME,
            use_responses_api=True,
            reasoning={"effort": REASONING_EFFORT},
            max_tokens=MAX_OUTPUT_TOKENS,
            timeout=30,
            max_retries=2,
        )
    if provider == "compat":  # OpenAI 형식(/v1/chat/completions)을 흉내 내는 다른 서버 — 수업용 Ollama 서버 등
        print('ollama로 모델 실행')
        from langchain_core.rate_limiters import InMemoryRateLimiter

        if not (COMPAT_BASE_URL and COMPAT_MODEL and COMPAT_API_KEY):
            raise ValueError("LLM_PROVIDER=compat이면 COMPAT_BASE_URL · COMPAT_MODEL · COMPAT_API_KEY를 .env에 적어야 한다")
        return ChatOpenAI(
            model=COMPAT_MODEL,
            base_url=COMPAT_BASE_URL,
            api_key=COMPAT_API_KEY,
            use_responses_api=True,
            temperature=0,
            max_tokens=MAX_OUTPUT_TOKENS,
            timeout=120,  # 로컬 모델은 느리다
            max_retries=3,  # 429(요청 한도)면 잠시 뒤 다시
            rate_limiter=InMemoryRateLimiter(requests_per_second=COMPAT_RPM / 60, max_bucket_size=1),  # 한 번에 하나씩, 1분 한도 안으로
        )
    raise ValueError(f"모르는 LLM_PROVIDER다: {provider} (openai | ollama | compat)")


# client = AsyncOpenAI(timeout=30, max_retries=2)
chat_model = make_chat_model()

answer_model = chat_model.with_structured_output(ChatAnswer, include_raw=True)
logger.info("답변 모델: %s", OLLAMA_MODEL if LLM_PROVIDER == "ollama" else MODEL_NAME)

class LLMError(Exception):
    """LLM 호출에 실패했을 때"""

async def generate_answer(messages: list[dict[str, str]]) -> tuple[ChatAnswer, dict[str, int]]:
    """대화를 보내고 ChatAnswer와 토큰 사용량을 돌려준다."""
    try:
        result = await answer_model.ainvoke(messages)
    except openai.AuthenticationError as e:
        logger.error("API 키 인증 실패")
        raise LLMError("API 키를 확인해야 한다") from e
    except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError) as e:
        logger.warning("LLM 일시 오류: %s", type(e).__name__)
        raise LLMError("잠시 후 다시 시도해야 한다") from e
    except openai.APIError as e:  # 그 밖의 모든 API 오류 (1장과 같다)
        logger.error("LLM 호출 실패: %s", type(e).__name__)
        raise LLMError("LLM 호출에 실패했다") from e
    except ValidationError as e:
        logger.error("응답이 스키마와 맞지 않는다: %s", e.error_count())
        raise LLMError("답변 형식이 올바르지 않다") from e
    except ConnectionError as e:  # STEP 07: Ollama 서버가 꺼져 있을 때
        logger.error("로컬 모델 서버에 연결하지 못했다: %s", OLLAMA_BASE_URL)
        raise LLMError("모델 서버에 연결하지 못했다") from e

    answer = result["parsed"]
    if answer is None:  # 형식에 맞는 답을 받지 못했다 (parsing_error에 이유가 있다)
        logger.warning("구조화 응답을 받지 못했다: %s", result["parsing_error"])
        raise LLMError("답변을 끝까지 받지 못했다")
    if not answer.answer.strip():
        logger.warning("빈 답변을 받았다")
        raise LLMError("답변을 받지 못했다. 다시 시도해야 한다")

    meta = result["raw"].usage_metadata or {}
    usage = {"input": meta.get("input_tokens", 0), "output": meta.get("output_tokens", 0)}
    reasoning = meta.get("output_token_details", {}).get("reasoning", 0)
    logger.info("LLM 응답 완료 (입력 %d / 출력 %d / 그중 추론 %d 토큰)", usage["input"], usage["output"], reasoning)
    return answer, usage

