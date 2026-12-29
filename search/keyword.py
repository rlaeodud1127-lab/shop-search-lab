"""미션 2. 상품별로 일치한 검색어 수를 센다."""
import re
from contextlib import closing

from db.connect import connect


def search(query: str, k: int = 5) -> list[str]:
    words = []
    for word in re.findall(r"[\w-]+", query.lower().replace("_", " ")):
        word = re.sub(r"(?<=..)(에서|으로|에는|에도|처럼|까지|부터|에|의|로|을|를|이|가|은|는|도|만)$", "", word)
        if word not in {"수", "있는", "거", "때", "원", "줄", "것", "살", "용품", "해"}:
            words.append(word)
    words = list(dict.fromkeys(words))[:32]
    if not words or k <= 0:
        return []
    score = " + ".join("max(body LIKE ?)" for _ in words)
    sql = f"""SELECT product_id, {score} AS hits FROM chunks
              GROUP BY product_id HAVING hits > 0 ORDER BY hits DESC, product_id LIMIT ?"""
    with closing(connect()) as db:
        rows = db.execute(sql, [f"%{word}%" for word in words] + [k])
        return [pid for pid, _ in rows]
