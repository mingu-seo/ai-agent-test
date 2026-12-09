# step05/tool_call_basic.py — 1장: 도구 호출 한 번 따라가기 (LLM 호출 비용이 든다)
import asyncio

from langchain_core.messages import HumanMessage, ToolMessage

from app.agent.tools import add_business_days, today, count_business_days
from app.llm import chat_model

tools = [add_business_days, today, count_business_days]
llm_with_tools = chat_model.bind_tools(tools)  # ① 도구 설명서를 모델에 붙인다
tools_by_name = {t.name: t for t in tools}


async def main() -> None:
    question = "2026-12-04에 출장에서 돌아왔어. 5일 뒤가 며칠이야?"
    #question = "오늘부터 3영업일 뒤는?"
    # question = "2026-11-01부터 2026-12-31까지 영업일이 몇일이야?"
    messages = [HumanMessage(question)]

    ai = await llm_with_tools.ainvoke(messages)  # ② 모델은 답 대신 '이 도구를 이렇게 불러 달라'고 한다
    print("text      :", repr(ai.text))
    print("tool_calls:", ai.tool_calls)

    messages.append(ai)
    for call in ai.tool_calls:
        result = tools_by_name[call["name"]].invoke(call["args"])  # ③ 실행은 우리 코드가 한다
        print("도구 결과 :", result)
        messages.append(ToolMessage(result, tool_call_id=call["id"]))  # ④ 결과를 돌려준다

    final = await llm_with_tools.ainvoke(messages)  # ⑤ 결과를 보고 답을 만든다
    print("최종 답   :", final.text)
    print("전체 출력 :", final)


asyncio.run(main())