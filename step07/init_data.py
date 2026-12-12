# step07/init_data.py — 3장: 빈 환경(CI 러너 · 새 팀원 PC · Docker)에서 데이터를 준비한다 (여러 번 실행해도 된다)
# 인사 DB(없을 때만) → 신청 테이블 · 내년 연차 → 실습 비밀번호(비어 있을 때만) → 벡터 DB(없을 때만, 임베딩 비용이 조금 든다)
import runpy
from pathlib import Path

from app.config import HR_DB_PATH

if not Path(HR_DB_PATH).exists():
    runpy.run_module("step05.make_hr_db", run_name="__main__")
runpy.run_module("step06.add_requests_table", run_name="__main__")
runpy.run_module("step07.add_passwords", run_name="__main__")

from app.rag.store import get_vectorstore  # noqa: E402 — 위의 DB 준비가 끝난 뒤에 불러온다

print(f"벡터 DB 준비 완료: 조항 {get_vectorstore()._collection.count()}개")