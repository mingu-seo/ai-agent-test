import streamlit as st

if "likes" not in st.session_state:
    st.session_state.likes = 0

st.metric("좋아요", st.session_state.likes)    # ① 먼저 그린다

if st.button("👍 좋아요"):                      # ② 버튼 처리는 나중
    st.session_state.likes += 1