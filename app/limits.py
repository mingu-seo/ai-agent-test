# app/limits.py — 요청 제한 (STEP 07 4장). URL이 공개되면 누구나 우리 API 크레딧을 쓸 수 있다
import time
from collections import defaultdict, deque
from datetime import date

from fastapi import Depends, HTTPException, status

from app.auth import current_employee
from app.config import DAILY_REQUEST_LIMIT, RATE_LIMIT_PER_MIN


class RateLimiter:
    """최근 window초 동안 key마다 몇 번 왔는지 세고, limit을 넘으면 False"""

    def __init__(self, limit: int, window: float = 60.0):
        self.limit, self.window = limit, window
        self.hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        q = self.hits[key]
        while q and now - q[0] >= self.window:  # 창 밖으로 나간 기록은 버린다
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


class DailyCounter:
    """서버 전체의 하루 요청 수. 날짜가 바뀌면 0부터 다시 센다 (비용 상한)"""

    def __init__(self, limit: int):
        self.limit, self.day, self.count = limit, date.today(), 0

    def allow(self, today: date | None = None) -> bool:
        today = today or date.today()
        if today != self.day:
            self.day, self.count = today, 0
        if self.count >= self.limit:
            return False
        self.count += 1
        return True


per_employee = RateLimiter(RATE_LIMIT_PER_MIN)
daily = DailyCounter(DAILY_REQUEST_LIMIT)


def limit_llm(employee_id: str = Depends(current_employee)) -> str:
    """LLM을 부르는 엔드포인트 앞에 둔다. 로그인 확인 → 직원별 분당 제한 → 서버 하루 상한"""
    if not per_employee.allow(employee_id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, f"질문이 너무 잦다. 1분에 {RATE_LIMIT_PER_MIN}번까지다",
                            headers={"Retry-After": "60"})
    if not daily.allow():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "오늘 처리할 수 있는 질문 수를 모두 썼다. 내일 다시 시도해야 한다")
    return employee_id