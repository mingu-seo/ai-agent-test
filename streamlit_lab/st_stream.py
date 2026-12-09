import time

import streamlit as st


def fake_stream(text: str):
    for word in text.split(" "):
        yield word + " "                  # 한 조각씩 돌려준다
        time.sleep(0.2)


if st.button("답변 받기"):
    with st.chat_message("assistant"):
        reply = st.write_stream(fake_stream("연차는 사용일 3일 전까지 전자결재로 신청해야 한다."))
    st.write(f"받은 답변: {reply!r}")