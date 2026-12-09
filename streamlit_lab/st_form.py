from datetime import date, timedelta

import streamlit as st

st.title("📝 연차 신청")

with st.form("leave_form"):
    name = st.text_input("이름")
    start = st.date_input("사용 시작일", value=date.today() + timedelta(days=7))
    days = st.number_input("사용 일수", min_value=1, max_value=15, value=1)
    reason = st.text_area("사유 (선택)")
    submitted = st.form_submit_button("신청")

if submitted:
    if not name.strip():
        st.error("이름을 입력해야 한다.")
    elif start < date.today() + timedelta(days=3):
        st.error("연차는 사용일 3일 전까지 신청해야 한다. (제2조)")
    else:
        st.success(f"{name}님, {start}부터 {days}일 연차 신청을 접수했다.")