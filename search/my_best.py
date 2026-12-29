"""미션 4. 벡터 검색에 가격 조건 처리 한 가지를 추가한다."""
import re
from contextlib import closing

from db.connect import connect
from search.vector import ranked


def price_condition(query):
    match = re.search(r"([\d,]+(?:\.\d+)?)?\s*(만|천)?\s*원\s*(미만|이하|이상|초과|넘는|안쪽|이내|까지|보다 싼|부터)", query)
    if not match or not (match[1] or match[2]):
        return None
    amount = float((match[1] or "1").replace(",", "")) * {"만": 10000, "천": 1000, None: 1}[match[2]]
    operator = {"미만": "<", "보다 싼": "<", "이상": ">=", "부터": ">=", "초과": ">", "넘는": ">"}.get(match[3], "<=")
    return operator, amount, query[:match.start()] + " " + query[match.end():]


def search(query: str, k: int = 5) -> list[str]:
    if not query.strip() or k <= 0:
        return []
    condition = price_condition(query)
    with closing(connect()) as db:
        if condition:
            operator, amount, query = condition
            rows = db.execute(f"SELECT id, price, category FROM products WHERE price {operator} ?", (amount,))
        else:
            rows = db.execute("SELECT id, price, category FROM products")
        categories = [row[0] for row in db.execute("SELECT DISTINCT category FROM products")]
        category = next((name for name in categories if name in query), None) if condition else None
        prices = {pid: price for pid, price, cat in rows if category is None or cat == category}
    if not prices:
        return []
    order = re.search(r"(가장|제일)\s*(비싼|저렴한|싼)|최고가|최저가", query)
    if order:
        query = query.replace(order[0], "")
    candidates = [pid for pid in ranked(query.strip()) if pid in prices]
    if order:
        candidates.sort(key=prices.get, reverse="비싼" in order[0] or "최고가" in order[0])
        # 가격 비교는 질문의 상품명과 맞는 후보들 사이에서만 한다.
        words = [word for word in query.split() if len(word) >= 2]
        with closing(connect()) as db:
            names = {pid: name for pid, name in db.execute("SELECT id, name FROM products")}
        matched = [pid for pid in candidates if any(word in names[pid] for word in words)]
        if matched:
            return matched[:k]
    return candidates[:k]
