# 확장 — streamlit_lab/trip_calc.py
import streamlit as st

MEAL_PER_DAY = 30000
HOTEL_PER_NIGHT = 100000

st.title("🧳 출장비 한도 계산")

with st.form("trip_form"):
    days = st.number_input("출장 일수", min_value=1, max_value=30, value=2)
    nights = st.number_input("숙박 일수", min_value=0, max_value=30, value=1)
    submitted = st.form_submit_button("계산")

if submitted:
    if nights >= days:
        st.error("숙박 일수는 출장 일수보다 적어야 한다.")
    else:
        meal = days * MEAL_PER_DAY
        hotel = nights * HOTEL_PER_NIGHT
        col1, col2, col3 = st.columns(3)
        col1.metric("식비 한도", f"{meal:,}원")
        col2.metric("숙박비 한도", f"{hotel:,}원")
        col3.metric("합계", f"{meal + hotel:,}원")