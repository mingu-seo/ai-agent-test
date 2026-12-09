import streamlit as st

if "likes" not in st.session_state:
    st.session_state.likes = 0


def add_like():
    st.session_state.likes += 1


st.metric("좋아요", st.session_state.likes)
st.button("👍 좋아요", on_click=add_like)       # 함수 이름만 넘긴다 (괄호 없음)