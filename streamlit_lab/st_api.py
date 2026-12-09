import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"


def call_api(method: str, path: str, **kwargs) -> requests.Response:
    try:
        r = requests.request(method, f"{API_URL}{path}", timeout=60, **kwargs)
    except requests.RequestException:
        st.error("서버에 연결할 수 없다. 서버가 켜져 있는지 확인한다.")
        st.stop()

    if r.status_code >= 400:
        try:
            detail = r.json().get("detail")
        except ValueError:                        # 본문이 JSON이 아닐 때 (예: 500)
            detail = r.text
        st.error(f"오류({r.status_code}): {detail}")
        st.stop()
    return r


r = call_api("GET", "/health")
st.write(r.json())