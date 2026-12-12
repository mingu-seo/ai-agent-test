# app/auth.py — 로그인과 토큰 (STEP 07 2장). 직원 번호는 요청 본문이 아니라 토큰에서 꺼낸다
import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import AUTH_SECRET, TOKEN_MINUTES

logger = logging.getLogger(__name__)

SECRET = AUTH_SECRET or secrets.token_hex(32)  # 비어 있으면 임시 키 → 서버를 다시 켜면 예전 토큰은 모두 무효
if not AUTH_SECRET:
    logger.warning("AUTH_SECRET이 비어 있어 임시 키를 만들었다. 배포할 때는 반드시 .env에 넣는다")
ALGORITHM = "HS256"
bearer = HTTPBearer(auto_error=False)  # 요청 헤더의 'Authorization: Bearer <토큰>'을 읽는다


def hash_password(password: str, salt: str | None = None) -> str:
    """비밀번호를 되돌릴 수 없는 값으로 바꾼다. DB에는 이 값만 저장한다."""
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000)  # 일부러 느리게 → 무작위 대입이 어렵다
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(hash_password(password, salt), stored)  # 비교 시간이 일정한 비교

# app/auth.py — 이어서
def create_token(employee_id: str) -> str:
    """직원 번호(sub)와 만료 시각(exp)을 담아 서명한 토큰을 만든다."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({"sub": employee_id, "exp": expires}, SECRET, algorithm=ALGORITHM)


def current_employee(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    """토큰을 검사하고 직원 번호를 돌려준다. 엔드포인트는 Depends(current_employee)로 받기만 하면 된다."""
    if cred is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "로그인이 필요하다", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(cred.credentials, SECRET, algorithms=[ALGORITHM])  # 서명 · 만료를 함께 검사한다
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "로그인이 만료됐다. 다시 로그인해야 한다")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "올바르지 않은 토큰이다")
    return payload["sub"]