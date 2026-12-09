from app.storage import load_conversation, save_conversation
import logging
from app.conversation import Conversation, ConversationError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("앵무새 챗봇입니다. '종료'를 입력하면 끝납니다.")

banned = ["비밀번호", "주민번호", "계좌"]
SESSION_ID = "me"

conv = Conversation.load(SESSION_ID)
print(f"이전 대화 {len(conv)}개를 불러왔다.")

while True:
    user_input = input("👤 ").strip()
    if user_input == "종료":
        break
    if user_input == "기록":
        for m in conv.messages:
            print(f"   [{m['role']}] {m['content']}")
        continue
    if any(word in user_input for word in banned):
        print("🤖 민감한 정보는 입력하지 마세요.")
        logger.warning("금칙어가 포함된 입력을 차단했다")
        continue
    logger.info("사용자 입력: %s", user_input) 
    try:
        conv.add("user", user_input)
    except ConversationError as e:
        print(f"🤖 {e}")
        continue
    reply = f"'{user_input.strip()}'라고 하셨네요."
    conv.add("assistant", reply)
    conv.save()
    print(f"🤖 {reply}")

print(f"총 메시지 수: {len(conv.messages)}")