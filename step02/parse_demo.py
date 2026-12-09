# step02/parse_demo.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT, SYSTEM_PROMPT
from app.schemas import ChatAnswer

client = OpenAI()

response = client.responses.parse(
    model=MODEL_NAME,
    instructions=SYSTEM_PROMPT,
    input="How many vacation days do I get?",
    text_format=ChatAnswer,
    reasoning={"effort": REASONING_EFFORT},
)

answer = response.output_parsed
print(type(answer).__name__)
print(answer.answer)
print(answer.category, answer.found_in_rules, answer.sources)
print(response.output_text)