# 도전 — streamlit_lab/ui_stream.py
import streamlit as st
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT, SYSTEM_PROMPT

st.set_page_config(page_title="사내 규정 도우미", page_icon="💬")
st.title("💬 사내 규정 도우미")


@st.cache_resource
def get_client() -> OpenAI:
    return OpenAI()


client = get_client()

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]


def reset_chat():
    st.session_state.messages = st.session_state.messages[:1]


with st.sidebar:
    st.button("대화 초기화", on_click=reset_chat)

for m in st.session_state.messages:
    if m["role"] == "system":
        continue
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if question := st.chat_input("질문을 입력하세요"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        stream = client.chat.completions.create(
            model=MODEL_NAME,
            messages=st.session_state.messages,
            reasoning_effort=REASONING_EFFORT,
            stream=True,
        )
        reply = st.write_stream(stream)

    st.session_state.messages.append({"role": "assistant", "content": reply})