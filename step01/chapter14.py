# step01/chapter14.py
import requests

url = "https://jsonplaceholder.typicode.com/posts/1"
response = requests.get(url, timeout=10)

print(response.status_code)
print(response.headers["Content-Type"])

data = response.json()
print(type(data))
print(data["id"], data["userId"])
print(data["title"])

response = requests.get(
    "https://jsonplaceholder.typicode.com/comments",
    params={"postId": 1},
    timeout=10,
)
print(response.url)

comments = response.json()
print(type(comments), len(comments))
print(comments[0]["email"])


new_post = {
    "title": "연차 신청 질문",
    "body": "연차는 며칠 전까지 신청해야 하나요?",
    "userId": 1,
}
response = requests.post(
    "https://jsonplaceholder.typicode.com/posts",
    json=new_post,
    timeout=10,
)
print(response.status_code)
print(response.json())

import requests



try:
    requests.get("http://127.0.0.1:9999", timeout=3)
except requests.ConnectionError as e:
    print("연결 실패:", type(e).__name__)


# 기본
user = requests.get("https://jsonplaceholder.typicode.com/users/1", timeout=10).json()
print(user["name"], "/", user["company"]["name"])

# 확장
todos = requests.get(
    "https://jsonplaceholder.typicode.com/todos",
    params={"userId": 1},
    timeout=10,
).json()
done = [t for t in todos if t["completed"]]
print(len(todos), len(done))

# 도전
import functools
import time

def retry(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        for attempt in range(1, 4):
            try:
                return func(*args, **kwargs)
            except (requests.ConnectionError, requests.Timeout) as e:
                print(f"[retry] {attempt}번째 실패: {type(e).__name__}")
                if attempt == 3:
                    raise
                time.sleep(1)
    return wrapper

@retry
def fetch_post(post_id: int) -> dict | None:
    #url = f"https://jsonplaceholder.typicode.com/posts/{post_id}"
    url = f"https://127.0.0.1/posts/{post_id}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()             # 4xx, 5xx이면 예외를 일으킨다
        return response.json()
    except requests.HTTPError as e:
        print(f"HTTP 에러: {e}")
    except requests.Timeout:
        print("응답 시간 초과")
    except requests.ConnectionError:
        print("서버에 연결할 수 없다")
    return None


print(fetch_post(1)["id"])
print(fetch_post(999))