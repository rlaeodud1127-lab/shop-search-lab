"""실행: python -m streamlit run app.py"""
import csv
import logging
from pathlib import Path
from subprocess import SubprocessError

import streamlit as st

from answer import answer, sections

ROOT = Path(__file__).resolve().parent
UI = ROOT / "ui"
SEARCH = {
    "my_best": "스마트 검색",
    "vector": "의미 검색",
    "keyword": "키워드 검색",
    "random_baseline": "무작위 검색",
}


@st.cache_data
def products():
    """상품 카드와 상세 보기에 사용할 공개 상품 설명을 읽는다."""
    with open(ROOT / "data" / "products.csv", encoding="utf-8") as file:
        items = {item["id"]: item for item in csv.DictReader(file)}
    for pid, item in items.items():
        item["details"] = [line.removeprefix(item["name"] + " - ") for line in sections(pid)[:-1]]
    return items


def get_reply(request):
    """화면에서 선택한 검색 방식으로 질문 한 건만 처리한다."""
    query = request["query"].strip()
    mode = request["mode"]
    if not query or len(query) > 650 or mode not in SEARCH:
        return {"error": "검색 방식과 질문 길이를 확인해 주세요."}
    try:
        text, ids = answer(mode, query)
        return {"text": text, "items": ids}
    except (SubprocessError, OSError, RuntimeError):
        logging.exception("상품 답변 생성 실패")
        return {"error": "답변을 불러오지 못했어요. 모델 설치와 Codex 또는 Claude 로그인을 확인해 주세요."}


st.set_page_config(page_title="고른 | 상품 검색 챗봇", page_icon="🛍️", layout="wide")
st.html("""
<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, .stAppDeployButton {display:none}
.stMainBlockContainer {max-width:none; padding:0 !important}
[data-testid="stMain"] {overflow:hidden}
</style>
""")
chat = st.components.v2.component(
    "goreun_chat",
    html=(UI / "chat.html").read_text(encoding="utf-8"),
    css=(UI / "chat.css").read_text(encoding="utf-8"),
    js=(UI / "chat.js").read_text(encoding="utf-8"),
)

# 버튼 클릭이나 대화 전환으로 이전 질문이 다시 실행되지 않게 한다.
request = chat(
    key="shop",
    data={"products": products(), "modes": SEARCH, "reply": st.session_state.get("reply")},
    on_ask_change=lambda: None,
).ask
if request and request["id"] != st.session_state.get("last_request"):
    st.session_state.last_request = request["id"]
    st.session_state.reply = {"id": request["id"], **get_reply(request)}
    st.rerun()
