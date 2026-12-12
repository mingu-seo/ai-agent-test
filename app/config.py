# app/config.py
import os
from app.prompts import load_prompt
from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "gpt-6-luna")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none")
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "800"))
SYSTEM_PROMPT = load_prompt("system", company="에이랩 주식회사")
HISTORY_TOKEN_BUDGET = int(os.getenv("HISTORY_TOKEN_BUDGET", "3000"))
JUDGE_EFFORT = os.getenv("JUDGE_EFFORT", "medium")

# STEP 03 — 문서 검색(RAG) 설정
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
RULES_PATH = os.getenv("RULES_PATH", "data/docs/alab_rules.pdf")
VECTORDB_DIR = os.getenv("VECTORDB_DIR", "data/vectordb")
TOP_K = int(os.getenv("TOP_K", "4"))

# STEP 04 — 검색 방법 설정
SEARCH_MODE = os.getenv("SEARCH_MODE", "vector")  # vector | keyword | hybrid
QUERY_REWRITE = os.getenv("QUERY_REWRITE", "none")  # none | rewrite | multi
RERANKER = os.getenv("RERANKER", "none")  # none | flashrank | cross-encoder
FETCH_K = int(os.getenv("FETCH_K", "12"))  # 리랭커에 넘길 후보 수
CROSS_ENCODER_MODEL = os.getenv("CROSS_ENCODER_MODEL", "BAAI/bge-reranker-v2-m3")
FLASHRANK_MODEL = os.getenv("FLASHRANK_MODEL", "ms-marco-MultiBERT-L-12")
MODEL_DIR = os.getenv("MODEL_DIR", "models")  # 내려받은 리랭커 모델을 둘 폴더
CHUNK_HEADER = os.getenv("CHUNK_HEADER", "none")  # none | chapter — 조항 앞에 장 이름 붙이기 (3장 실험 → 8장 적용)

# STEP 05 — 에이전트 설정
HR_DB_PATH = os.getenv("HR_DB_PATH", "data/hr.db")  # 직원 연차 기록 (읽기 전용으로 연다)
AGENT_MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "6"))  # 도구를 부르는 최대 횟수 (무한 반복 방지)
MCP_ENABLED = os.getenv("MCP_ENABLED", "false") == "true"  # MCP 시간 서버를 도구로 붙일지

# STEP 06 — 그래프 · 기억 · 승인 설정
RAG_CHECK = os.getenv("RAG_CHECK", "false") == "true"  # search_rules가 찾은 조항을 채점하고, 쓸모없으면 다시 찾을지 (2장)
RAG_MAX_RETRIES = int(os.getenv("RAG_MAX_RETRIES", "1"))  # 다시 찾는 최대 횟수 (2장)
MEMORY_KEEP_TURNS = int(os.getenv("MEMORY_KEEP_TURNS", "3"))  # 요약하지 않고 그대로 두는 최근 대화 수 (3장)
CHECKPOINT_DB = os.getenv("CHECKPOINT_DB", "data/checkpoints.db")  # 대화 기억 · 승인 대기 상태를 저장할 파일 (7장)

# app/config.py — STEP 06 설정 아래에 추가

# STEP 07 — 모델 선택 · 인증 · 요청 제한 · 로그
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # openai | ollama — 답을 만드는 모델 (2장)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")  # LLM_PROVIDER=ollama일 때 쓸 로컬 모델 (2장)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")  # Ollama 서버 주소 (2장, Docker에서는 host.docker.internal)
AUTH_SECRET = os.getenv("AUTH_SECRET", "")  # 토큰 서명 키. 비어 있으면 서버를 켤 때마다 새로 만든다 (2장)
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "480"))  # 로그인 토큰 유효 시간(분) (2장)
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "10"))  # 직원 한 명이 1분에 보낼 수 있는 질문 수 (4장)
DAILY_REQUEST_LIMIT = int(os.getenv("DAILY_REQUEST_LIMIT", "500"))  # 서버 전체가 하루에 받는 질문 수 상한 (4장)
LOG_FILE = os.getenv("LOG_FILE", "data/ai_agent.log")  # 비워 두면 파일에 쓰지 않고 화면(stdout)에만 (6장, Docker)

# LLM_PROVIDER=compat — OpenAI 형식(/v1)으로 여는 다른 모델 서버 (수업용 Ollama 서버, vLLM, LiteLLM 등)
COMPAT_BASE_URL = os.getenv("COMPAT_BASE_URL", "https://llm.codro.it/v1")  # 예: https://llm.example.com/v1 (/v1까지 적는다)
COMPAT_MODEL = os.getenv("COMPAT_MODEL", "class-qwen3")  # 서버가 정한 모델 이름
COMPAT_API_KEY = os.getenv("COMPAT_API_KEY", "")  # 그 서버의 키 (OpenAI 키와 다르다)
COMPAT_RPM = int(os.getenv("COMPAT_RPM", "10"))  # 서버가 허용하는 1분 요청 수 — 넘지 않게 스스로 늦춘다