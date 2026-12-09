import streamlit as st

st.title("📄 문서 검색")

uploaded = st.file_uploader("텍스트 파일을 올리세요", type=["txt"])
if uploaded is None:
    st.info("data/regulations.txt를 올려 보자.")
    st.stop()                                    # 여기서 실행을 멈춘다

text = uploaded.getvalue().decode("utf-8")
st.caption(f"{uploaded.name} · {len(text.splitlines())}줄")

keyword = st.text_input("검색어")
if keyword:
    lines = [line for line in text.splitlines() if keyword in line]
    st.write(f"**{len(lines)}줄**을 찾았다.")
    for line in lines:
        st.markdown(f"- {line}")