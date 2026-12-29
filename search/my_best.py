"""미션 4. 기존 벡터 검색 순위에 상품 가격만 반영한다."""
import re
from contextlib import closing

from db.connect import connect
from search.vector import ranked

# 화면의 표시 개수가 달라져도 가격을 비교하는 후보는 동일하게 유지한다.
COMPARE_LIMIT = 5


def price_condition(query: str):
    """'2만 원 이하', '만 원 안쪽', '10,000원 넘는' 등을 비교식으로 바꾼다."""
    match = re.search(
        r"(\d[\d,]*(?:\.\d+)?)?\s*(만|천)?\s*원\s*"
        r"(미만|이하|이상|초과|넘는|안쪽|이내|까지|보다 싼|부터)", query
    )
    if not match or not (match[1] or match[2]):
        return None
    unit = {"만": 10000, "천": 1000, None: 1}[match[2]]
    amount = float((match[1] or "1").replace(",", "")) * unit
    operator = {"미만": "<", "보다 싼": "<", "이상": ">=", "부터": ">=",
                "초과": ">", "넘는": ">"}.get(match[3], "<=")
    return operator, amount


def search(query: str, k: int = 5) -> list[str]:
    if not query.strip() or k <= 0:
        return []
    candidates = list(ranked(query))
    condition = price_condition(query)
    order = re.search(r"(가장|제일)\s*(비싼|저렴한|싼)|최고가|최저가", query)
    if not condition and not order:
        return candidates[:k]

    with closing(connect()) as db:
        if condition:
            operator, amount = condition
            rows = db.execute(f"SELECT id, price FROM products WHERE price {operator} ?", (amount,))
        else:
            rows = db.execute("SELECT id, price FROM products")
        prices = dict(rows)

    candidates = [pid for pid in candidates if pid in prices]
    if order:
        expensive = "비싼" in order[0] or "최고가" in order[0]
        candidates = sorted(candidates[:COMPARE_LIMIT], key=prices.get, reverse=expensive)
    return candidates[:k]
