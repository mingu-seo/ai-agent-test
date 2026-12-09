class Conversation:
    def __init__(self, session_id):
        self.session_id = session_id
        self.messages = []

    def add(self, role, content):
        self.messages.append({"role": role, "content": content})


a = Conversation("user01")
b = Conversation("user02")
a.add("user", "연차는 며칠이야?")

print(a.session_id, a.messages)
print(b.session_id, b.messages)
print(type(a))

def greet():
    return "안녕하세요"

say = greet               # 함수를 변수에 담는다 (괄호 없음)
print(say())


def shout(func):          # 함수를 받아서(함수를 인자로 받는다)
    def wrapper():
        return func() + "!!!"
    return wrapper        # 새 함수를 돌려준다

loud_greet = shout(greet)
print(loud_greet())

import functools
import time


def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"[timer] {func.__name__} 실행 시간: {elapsed:.2f}초")
        return result
    return wrapper


@timer
def slow_answer(question):
    time.sleep(0.5)                  # LLM 호출을 흉낸다
    return f"'{question}'에 대한 답변"

print(slow_answer("연차는 며칠이야?"))
print(slow_answer.__name__)

def retry(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        for attempt in range(1, 4):
            try:
                return func(*args, **kwargs)
            except ConnectionError as e:
                print(f"[retry] {attempt}번째 실패: {e}")
                if attempt == 3:
                    raise
                time.sleep(0.5)
    return wrapper


state = {"calls": 0}

@retry
def call_llm(question):
    state["calls"] += 1
    if state["calls"] < 3:
        raise ConnectionError("LLM 서버 응답 없음")
    return f"'{question}'에 대한 답변"

print(call_llm("출장비 한도는?"))