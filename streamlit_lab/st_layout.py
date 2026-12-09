import streamlit as st

st.set_page_config(page_title="규정 뷰어", page_icon="📚")


@st.cache_data
def load_sections(path: str) -> dict[str, list[str]]:
    sections = {}
    title = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("제") and "조" in line:
                title = line
                sections[title] = []
            elif title and line:
                sections[title].append(line)
    return sections


sections = load_sections("data/regulations.txt")

# ① 사이드바
with st.sidebar:
    st.header("📚 에이랩 사내 규정")
    selected = st.radio("조항 선택", list(sections.keys()))

st.title(selected)
lines = sections[selected]

# ② 탭
tab_text, tab_info = st.tabs(["본문", "정보"])

with tab_text:
    for line in lines:
        st.markdown(f"- {line}")

with tab_info:
    # ③ 컬럼
    col1, col2 = st.columns(2)
    col1.metric("문장 수", len(lines))
    col2.metric("글자 수", sum(len(line) for line in lines))

# ④ 접었다 펴기
with st.expander("규정 전체 목록 보기"):
    for title in sections:
        st.write(title)