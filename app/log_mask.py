# app/log_mask.py — 로그에 민감한 값이 남지 않게 가린다 (STEP 07 4장, OWASP LLM02)
import logging
import re

PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9_\-]{10,}"), "sk-***"),  # OpenAI API 키
    (re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+"), "<token>"),  # 로그인 토큰(JWT)
    (re.compile(r"(?<!\d)\d{6}-?[1-4]\d{6}(?!\d)"), "<주민번호>"),  # \b 대신 '앞뒤가 숫자가 아님' — 한글 조사가 붙어도 잡는다
    (re.compile(r"(?<!\d)01[016789]-?\d{3,4}-?\d{4}(?!\d)"), "<전화번호>"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<이메일>"),
]


def mask(text: str) -> str:
    for pattern, repl in PATTERNS:
        text = pattern.sub(repl, text)
    return text


class MaskFilter(logging.Filter):
    """로그 한 줄이 완성된 뒤(인자까지 채운 뒤) 가린다. 핸들러에 붙인다."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = mask(record.getMessage())
        record.args = None  # 이미 채운 글이므로 인자는 비운다
        return True