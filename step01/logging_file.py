# step01/logging_file.py
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(),                                    # 화면에
        logging.FileHandler("data/ai_agent.log", encoding="utf-8"),  # 파일에
    ],
)
logger = logging.getLogger("ai_agent")

def handle(question):
    logger.info("질문 수신: %s", question)
    try:
        days = int(question)
    except ValueError:
        logger.exception("숫자 변환 실패")
        return None
    return days

handle("15")
handle("열다섯")


# 기본
def safe_int(text, default=0):
    try:
        return int(text)
    except ValueError:
        return default

print(safe_int("열다섯"))


import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_conversation(session_id):
    path = Path("data") / f"{session_id}.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        logger.warning("대화 파일이 깨져 새로 시작한다: %s", path)
        return []

print(load_conversation('broken'))