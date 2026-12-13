# app/main.py
import logging
from pathlib import Path

from fastapi import Depends, FastAPI

from app.auth import current_employee
from app.routers import agent, ask, auth, chat
from contextlib import asynccontextmanager

from app.agent.service import close_checkpointer
from app.config import LOG_FILE
from app.log_mask import MaskFilter

from app.limits import limit_llm

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield  # 서버가 도는 동안
    await close_checkpointer()  # 서버가 꺼질 때: 대화 저장소(checkpoints.db) 연결을 닫는다 (STEP 06)



Path("data").mkdir(exist_ok=True)
handlers = [logging.StreamHandler()]
if LOG_FILE:
    Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
    handlers.append(logging.FileHandler(LOG_FILE, encoding="utf-8"))
for h in handlers:
    h.addFilter(MaskFilter())
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s", handlers=handlers)

app = FastAPI(title="사내 규정 도우미 API", version="0.6.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(chat.router, dependencies=[Depends(current_employee)])
app.include_router(ask.router, dependencies=[Depends(current_employee)])
app.include_router(agent.router, dependencies=[Depends(current_employee)])  # STEP 05

@app.get("/health")
def health():
    return {"status": "ok"}