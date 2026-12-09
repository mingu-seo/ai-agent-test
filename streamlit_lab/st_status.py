import time

import streamlit as st

st.success("저장했다.")
st.info("규정 문서는 매월 갱신된다.")
st.warning("답변은 참고용이다.")
st.error("서버에 연결할 수 없다.")

if st.button("답변 만들기"):
    with st.status("답변을 준비하는 중...") as status:
        st.write("규정 문서를 찾는 중...")
        time.sleep(1)
        st.write("답변을 만드는 중...")
        time.sleep(1)
        status.update(label="완료!", state="complete")
    st.toast("답변이 준비됐다!", icon="✅")