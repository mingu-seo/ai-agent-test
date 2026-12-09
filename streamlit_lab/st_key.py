import streamlit as st

st.text_input("이름", key="name")
st.write(f"session_state에 저장된 값: {st.session_state.name}")