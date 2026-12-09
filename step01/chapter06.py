conversation = [
    {"role": "system", "content": "너는 사내 규정 도우미다."},
    {"role": "user", "content": "연차는 며칠이야?"},
    {"role": "assistant", "content": "입사 1년 이상이면 연 15일이다."},
    {"role": "user", "content": "출장비 한도는?"},
    {"role": "assistant", "content": "식비 30,000원, 숙박비 100,000원이다."},
]

message = conversation[1]

if message["role"] == "user":
    print("사용자 질문이다")

role = "assistant"

if role == "user":
    prefix = "👤"
elif role == "assistant":
    prefix = "🤖"
else:
    prefix = "⚙️"

print(prefix)

user_input = "   "

if not user_input.strip():
    print("질문을 입력해 주세요.")

for message in conversation:
    print(message["role"], ":", message["content"])

for i, message in enumerate(conversation):
    print(i, message["role"])

for message in conversation:
    if message["role"] == "system":
        continue                      # 이번 차례는 건너뛴다
    if message["role"] == "user":
        print(f"👤 {message['content']}")
    else:
        print(f"🤖 {message['content']}")

banned = ["비밀번호", "주민번호", "계좌"]
text = "내 비밀번호를 바꾸고 싶어"

found = False
for word in banned:
    if word in text:
        found = True
        break                         # 더 볼 필요 없으니 멈춘다
print(found)

for i in range(3):
    print(i)

# questions = []
# for m in conversation:
#     if m["role"] == "user":
#         questions.append(m["content"])
questions = [
    m["content"]
    for m in conversation
    if m["role"] == "user"
]
print('컴프리헨션',questions)


lengths = [len(m["content"]) for m in conversation]
print(lengths)


print(any(word in text for word in banned))

counts = {}
for m in conversation:
    counts[m["role"]] = counts.get(m["role"], 0) + 1
print(counts)

# 기본
for m in conversation:
    if m["role"] == "assistant":
        print(f"🤖 {m['content']}")

# 확장
long_roles = [m["role"] for m in conversation if len(m["content"]) >= 10]
print(long_roles)      # ['system', 'assistant', 'assistant']