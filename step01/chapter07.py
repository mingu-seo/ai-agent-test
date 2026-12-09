# 함수 정의
def greet():
    print("안녕하세요. 사내 규정 도우미입니다.")

# 함수 호출(실행)
greet()
greet()

def make_message(role, content):
    return {"role": role, "content": content}

msg = make_message("user", "연차는 며칠이야?")
print(msg)

result = print("hi")
print(result)

def add_message(conversation, role, content):
    conversation.append(make_message(role, content))

conversation = []
add_message(conversation, "system", "너는 사내 규정 도우미다.")
add_message(conversation, "user", "연차는 며칠이야?")
add_message(conversation, "assistant", "입사 1년 이상이면 연 15일이다.")
add_message(conversation, "user", "출장비 한도는?")

print(len(conversation))


def last_messages(conversation, n=2):
    return conversation[-n:]

print(len(last_messages(conversation)))       # n을 안 주면 2
print(len(last_messages(conversation, 3)))    # 위치로 전달
print(last_messages(conversation, n=1))       # 이름으로 전달

def format_history(conversation, show_system=False):
    lines = []
    for m in conversation:
        if m["role"] == "system" and not show_system:
            continue
        lines.append(f"[{m['role']}] {m['content']}")
    return "\n".join(lines)

print(format_history(conversation))
print("---")
print(format_history(conversation, show_system=True))

def count_by_role(conversation):
    user_count = 0
    assistant_count = 0
    for m in conversation:
        if m["role"] == "user":
            user_count += 1
        elif m["role"] == "assistant":
            assistant_count += 1
    return user_count, assistant_count

users, assistants = count_by_role(conversation)
print(users, assistants)

def contains_banned(text, banned=("비밀번호", "주민번호", "계좌")):
    """금칙어가 하나라도 있으면 True를 돌려준다."""
    return any(word in text for word in banned)

print(contains_banned("비밀번호 바꾸는 법"))
print(contains_banned("연차 신청 방법"))
print(contains_banned("메신저 전송", banned=["메신저"]))

total = 0

def add_cost(cost):
    total = cost        # 함수 안에서 새로 만든 변수
    return total

add_cost(5)
print(total)

total = 0

def add_cost2(cost):
    global total
    total = cost

add_cost2(5)
print(total)

def start_message2(role, content, conversation=[]):
    conversation.append({"role": role, "content": content})
    return conversation

a = start_message2("user", "첫 대화")
b = start_message2("user", "새 대화")
print(b)

def start_message(role, content, conversation=None):
    if conversation is None:
        conversation = []
    conversation.append({"role": role, "content": content})
    return conversation

print(start_message("user", "첫 대화"))
print(start_message("user", "새 대화"))

# 기본
ALLOWED_ROLES = {"system", "user", "assistant"}

Message = dict[str, str]
Conversation = list[Message]

def is_valid_message(message: Message)-> bool:
    content = message.get("content")
    return message.get("role") in ALLOWED_ROLES and isinstance(content, str) and bool(content.strip())

print(is_valid_message({"role": "user", "content": "연차?"}))     # True
print(is_valid_message({"role": "admin", "content": "연차?"}))    # False
print(is_valid_message({"role": "user", "content": "   "}))        # False

# 확장
def trim_history(conversation: Conversation, max_messages: int = 2)-> Conversation:
    system = [m for m in conversation if m["role"] == "system"]
    others = [m for m in conversation if m["role"] != "system"]
    return system + others[-max_messages:]

for m in trim_history(conversation):
    print(m["role"], m["content"])

# 도전
def estimate_tokens(text: str)-> int:
    return len(text) // 2 + 1

def total_tokens(conversation: Conversation)-> int:
    return sum(estimate_tokens(m["content"]) for m in conversation)