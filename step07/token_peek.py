# step07/token_peek.py — 2장: 토큰(JWT) 안을 들여다본다. 서명은 '위조 방지'일 뿐 '암호화'가 아니다
import base64
import json

import jwt

from app.auth import SECRET, create_token

token = create_token("E001")
header, payload, signature = token.split(".")
print("토큰:", token[:60], "...")
print("① 머리(header):", base64.urlsafe_b64decode(header + "==").decode())
print("② 내용(payload):", base64.urlsafe_b64decode(payload + "==").decode(), " ← 누구나 읽을 수 있다")
print("③ 서명(signature):", signature[:20], "...")

forged = json.dumps({"sub": "E002", "exp": 4102444800}).encode()  # 내용을 E002로 바꿔 본다
fake = f"{header}.{base64.urlsafe_b64encode(forged).decode().rstrip('=')}.{signature}"
try:
    jwt.decode(fake, SECRET, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("④ 내용을 E002로 바꾼 토큰 → 서명이 맞지 않아 거절된다 (InvalidSignatureError)")