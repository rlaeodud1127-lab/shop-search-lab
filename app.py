"""실행: python -m streamlit run app.py"""
import csv
from pathlib import Path
from subprocess import SubprocessError

import streamlit as st

from answer import answer, sections

ROOT = Path(__file__).resolve().parent
SEARCH = {"my_best": "조건 + 뜻", "vector": "뜻", "keyword": "키워드", "random_baseline": "무작위"}
with open(ROOT / "data" / "products.csv", encoding="utf-8") as file:
    PRODUCTS = {item["id"]: item for item in csv.DictReader(file)}


def show_products(ids, text):
    for column, pid in zip(st.columns(len(ids)), ids):
        item = PRODUCTS[pid]
        with column.container(border=True):
            st.caption(f"{item['category']}   ·   {pid}")
            st.markdown(f"**{item['name']}**")
            st.write(f"{int(item['price']):,}원")
            if f"[{pid}]" in text:
                st.badge("답변에 인용", color="green")
            with st.expander("상세 보기"):
                st.caption(item["sku"])
                for line in sections(pid)[:-1]:
                    st.write(line.removeprefix(item["name"] + " - "))


st.set_page_config(page_title="고른 | 상품 검색", page_icon="🌿")
st.markdown("""<style>
.stMainBlockContainer {max-width: 960px; padding-top: 3.5rem}
.stApp {background: #f7f8f4; color: #193f35}
[data-testid="stVerticalBlockBorderWrapper"] {background: white; border-radius: 16px}
h1,h2,h3 {letter-spacing: -.045em}
.stFormSubmitButton button {background: #185b48; color:white; border:0}
</style>""", unsafe_allow_html=True)
st.markdown("**고른　/　상품 검색 챗봇**")
st.title("어떤 상품을 찾으세요?")
st.caption("상품 72개의 상세 설명에서 답과 근거를 찾아드려요.")
with st.form("question"):
    entry, submit = st.columns([5, 1], vertical_alignment="bottom")
    query = entry.text_input("상품 질문", placeholder="예: 세탁기로 빨 수 있는 패딩 있어요?", label_visibility="collapsed")
    sent = submit.form_submit_button("찾기", use_container_width=True)
    mode = st.pills("검색 방식", list(SEARCH), format_func=SEARCH.get, default="my_best")

if sent:
    st.session_state.pop("result", None)
    if not query.strip():
        st.warning("상품명이나 필요한 조건을 입력해 주세요.")
    else:
        try:
            with st.spinner("상품 설명에서 근거를 찾고 있어요."):
                reply, items = answer(mode or "my_best", query.strip())
                st.session_state.result = (query, reply, items)
        except (SubprocessError, OSError, RuntimeError) as error:
            st.error("답변을 불러오지 못했어요. 모델 설치와 Codex 또는 Claude 로그인을 확인해 주세요.")
            st.caption(type(error).__name__)

if "result" in st.session_state:
    question, reply, items = st.session_state.result
    st.subheader(question)
    st.write(reply)
    if items:
        st.subheader("참고한 상품")
        show_products(items, reply)
