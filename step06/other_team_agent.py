# 도전 — step06/other_team_agent.py: 우리 MCP 서버만 쓰는 '다른 팀의 에이전트' (LLM 호출 비용이 든다)
# 먼저 다른 터미널에서: uv run python -m app.mcp_server --http
import asyncio

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.llm import chat_model


async def main() -> None:
    client = MultiServerMCPClient({"alab": {"url": "http://127.0.0.1:8001/mcp", "transport": "streamable_http"}})
    agent = create_agent(chat_model, await client.get_tools(), system_prompt="에이랩 규정 도구로 확인한 내용만 짧게 답한다.")
    for q in ["제26조가 뭐야?", "할머니가 돌아가시면 휴가 며칠?"]:
        state = await agent.ainvoke({"messages": [{"role": "user", "content": q}]})
        used = [c["name"] for m in state["messages"] for c in getattr(m, "tool_calls", [])]
        print(f"Q. {q}\n  도구: {used}\n  A. {state['messages'][-1].text}")


asyncio.run(main())