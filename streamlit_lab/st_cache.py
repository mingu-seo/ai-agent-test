import time

import streamlit as st


@st.cache_data
def load_regulations(path: str) -> str:
    time.sleep(2)                                 # 큰 파일을 읽는다고 가정
    with open(path, encoding="utf-8") as f:
        return f.read()


start = time.perf_counter()
text = load_regulations("data/regulations.txt")
elapsed = time.perf_counter() - start

st.write(f"읽는 데 걸린 시간: {elapsed:.2f}초")
st.write(f"줄 수: {len(text.splitlines())}")
st.button("다시 실행")