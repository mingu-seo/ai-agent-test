import streamlit as st

st.title("첫 Streamlit 앱")
st.write("Streamlit은 파이썬 코드만으로 웹 화면을 만든다.")

name = st.text_input("이름을 입력하세요")
if st.button("인사하기"):
    st.write(f"안녕하세요, {name}님!")