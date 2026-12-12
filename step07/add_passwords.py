# step07/add_passwords.py — 2장: 실습용 직원 비밀번호를 인사 DB에 넣는다 (여러 번 실행해도 된다)
# 비밀번호가 비어 있는 직원만 채운다. 모두 다시 정하려면 --reset
import sqlite3
import sys
from contextlib import closing

from app.auth import hash_password
from app.config import HR_DB_PATH

DEMO_PASSWORD = "alab1234"  # 실습용. 실제 서비스라면 직원이 직접 정하고, 이 파일은 저장소에 두지 않는다

with closing(sqlite3.connect(HR_DB_PATH)) as conn, conn:
    columns = [row[1] for row in conn.execute("PRAGMA table_info(employees)")]
    if "password_hash" not in columns:
        conn.execute("ALTER TABLE employees ADD COLUMN password_hash TEXT")
    where = "" if "--reset" in sys.argv else " WHERE password_hash IS NULL"
    ids = [row[0] for row in conn.execute("SELECT employee_id FROM employees" + where)]
    for emp in ids:
        conn.execute("UPDATE employees SET password_hash = ? WHERE employee_id = ?", (hash_password(DEMO_PASSWORD), emp))
    sample = conn.execute("SELECT employee_id, password_hash FROM employees LIMIT 1").fetchone()
print(f"{HR_DB_PATH}: 직원 {len(ids)}명 비밀번호 설정 (실습용 '{DEMO_PASSWORD}')")
print(f"저장된 값 예: {sample[0]} → {sample[1][:40]}...")