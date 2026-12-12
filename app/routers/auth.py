# app/routers/auth.py — 로그인 API (STEP 07 2장)
import logging
import sqlite3
from contextlib import closing

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agent import tools as agent_tools
from app.auth import create_token, verify_password

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    employee_id: str = Field(pattern=r"^E\d{3}$", examples=["E001"])
    password: str = Field(min_length=1, max_length=100)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    employee_id: str
    name: str


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    with closing(sqlite3.connect(f"file:{agent_tools.HR_DB_PATH}?mode=ro", uri=True)) as conn:  # 읽기 전용
        row = conn.execute("SELECT name, password_hash FROM employees WHERE employee_id = ?", (req.employee_id,)).fetchone()
    if row is None or not row[1] or not verify_password(req.password, row[1]):
        logger.warning("로그인 실패: %s", req.employee_id)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "직원 번호나 비밀번호가 틀렸다")  # 어느 쪽이 틀렸는지 알려 주지 않는다
    logger.info("로그인: %s", req.employee_id)
    return LoginResponse(access_token=create_token(req.employee_id), employee_id=req.employee_id, name=row[0])