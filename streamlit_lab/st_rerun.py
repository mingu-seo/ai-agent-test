import streamlit as st

print("스크립트 실행!")                       # 터미널에 찍힌다

# ① 일반 변수
count = 0
if st.button("일반 변수 +1"):
    count += 1
st.write(f"일반 변수: {count}")

# ② session_state
if "count" not in st.session_state:
    st.session_state.count = 0
if st.button("session_state +1"):
    st.session_state.count += 1
st.write(f"session_state: {st.session_state.count}")