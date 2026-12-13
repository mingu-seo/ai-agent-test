# step07/stream_client.py — 6장: /agent/stream을 화면 없이 받아 본다 (서버를 먼저 켠다)
import json
import sys

import requests

API_URL = "http://127.0.0.1:8000"
question = sys.argv[1] if len(sys.argv) > 1 else "내 연차 며칠 남았어?"

login = requests.post(f"{API_URL}/auth/login", json={"employee_id": "E001", "password": "alab1234"}, timeout=10).json()
headers = {"Authorization": f"Bearer {login['access_token']}"}

with requests.post(f"{API_URL}/agent/stream", json={"question": question, "thread_id": "stream-demo"},
                   headers=headers, stream=True, timeout=180) as r:  # stream=True: 다 받을 때까지 기다리지 않는다
    for line in r.iter_lines(decode_unicode=True):  # 한 줄씩 도착하는 대로
        if line.startswith("data: "):
            event = json.loads(line[6:])
            if event["type"] == "done":
                print(f"[done] 답: {event['answer']} / 승인 대기: {event['pending']}")
            else:
                print(f"[{event['type']}]", {k: v for k, v in event.items() if k != "type"})