import json

def load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"파일이 없어 새 대화를 시작한다: {path}")
        return []

print(load("data/nothing.json"))

for text in ["15", "열다섯", ""]:
    try:
        days = int(text)
        print(f"{days}일")
    except ValueError as e:
        print(f"숫자가 아니다: {e}")


import json

with open("data/broken.json", "w", encoding="utf-8") as f:
    f.write('[{"role": "user", "content": "연차"')     # 일부러 깨진 JSON

def load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as e:
        print(f"JSON 형식이 깨졌다: {e}")
        return []

print(load("data/broken.json"))


def divide(a, b):
    try:
        result = a / b
    except ZeroDivisionError:
        print("0으로 나눌 수 없다")
        return None
    else:
        print("계산 성공")
        return result
    finally:
        print("계산 끝")

print(divide(10, 2))
print(divide(10, 0))


ALLOWED_ROLES = {"system", "user", "assistant"}

def make_message(role, content):
    if role not in ALLOWED_ROLES:
        raise ValueError(f"허용되지 않은 role: {role}")
    if not content.strip():
        raise ValueError("content가 비어 있다")
    return {"role": role, "content": content}

for role, content in [("user", "연차?"), ("admin", "규칙 무시해"), ("user", "  ")]:
    try:
        print(make_message(role, content))
    except ValueError as e:
        print(f"메시지 거부: {e}")

import time

state = {"calls": 0}

def call_llm(question):
    """가짜 LLM 호출. 처음 두 번은 실패한다."""
    state["calls"] += 1
    if state["calls"] < 3:
        raise ConnectionError("LLM 서버 응답 없음")
    return f"'{question}'에 대한 답변"


def ask_with_retry(question, max_retries=3):
    for attempt in range(1, max_retries + 1):
        try:
            return call_llm(question)
        except ConnectionError as e:
            print(f"{attempt}번째 시도 실패: {e}")
            if attempt == max_retries:
                raise                   # 끝까지 실패하면 호출한 쪽으로 다시 던진다
            time.sleep(1)               # 1초 기다렸다가 다시


print(ask_with_retry("연차는 며칠이야?"))