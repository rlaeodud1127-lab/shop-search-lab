"""미션 1·2. 소제목별로 원문을 검증하고 검색 DB에 넣는다."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from db.connect import connect
from llm import ask

CACHE = Path(__file__).parent / "data" / "chunks.json"


def split_page(pid, name, category, price, page):
    header = f"[{name} · {category} · {price:,}원] "
    info, *blocks = page.split("\n## ")
    yield {"product_id": pid, "section": "상품 정보", "body": header + info.strip()}
    for block in blocks:
        title, _, body = block.partition("\n")
        if title.strip() != "배송과 교환":
            yield {"product_id": pid, "section": title.strip(), "body": header + body.strip()}


def plan(batch):
    """AI는 나눌 위치를 고르고, 실제 문장은 원문에서 복사한다."""
    prompt = """도구 없이 상품별로 의미가 독립된 검색 조각을 골라라.
상품 정보부터 시작해 소제목마다 나누고 공통 배송과 교환을 제외한다.
원문을 유지하고 머리말 포함 400자 이내로 한다. 상품 정보는 0, 다음 구역부터 1,2,...다.
각 상품별 남길 구역 번호를 JSON 객체 하나로만 반환해라. 예: {"상품ID":[0,1,2]}"""
    result = ask("\n".join(pid + "\n" + page for pid, *_, page in batch), system=prompt)
    if os.getenv("FAKE_LLM") == "1":
        return {}
    return json.loads(result[result.index("{"):result.rindex("}")+1])


def ai_chunks(pages):
    batches = [pages[i:i+12] for i in range(0, len(pages), 12)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        choices = {pid: ids for group in pool.map(plan, batches) for pid, ids in group.items()}
    for row in pages:
        blocks = ["상품 정보"] + [b.partition("\n")[0].strip() for b in row[-1].split("\n## ")[1:]]
        selected = {blocks[i] for i in choices[row[0]]}
        for piece in split_page(*row):
            if piece["section"] in selected:
                yield piece


def main():
    with closing(connect()) as db:
        pages = db.execute("""SELECT id, name, category, price, body FROM products
                              JOIN pages ON id = product_id ORDER BY id""").fetchall()
        if os.getenv("FAKE_LLM") == "1":
            plan(pages[:12])
            print("모의 호출 완료. 저장 생략")
            return
        expected = [piece for row in pages for piece in split_page(*row)]
        if CACHE.exists():
            pieces = json.loads(CACHE.read_text(encoding="utf-8"))
        else:
            pieces = expected if "--headings" in sys.argv else list(ai_chunks(pages))
        originals = {row[0]: row[-1] for row in pages}
        if pieces != expected or len(originals) != db.execute("SELECT count(*) FROM products").fetchone()[0]:
            raise ValueError("상품 또는 원문이 변경되었습니다. 조각 파일을 확인하세요.")
        for piece in pieces:
            body = piece["body"]
            if len(body) > 400 or body.split("] ", 1)[1] not in originals[piece["product_id"]]:
                raise ValueError(piece)
        if not CACHE.exists():
            CACHE.write_text(json.dumps(pieces, ensure_ascii=False, indent=2), encoding="utf-8")
        rows = [(i, p["product_id"], p["section"], p["body"]) for i, p in enumerate(pieces, 1)]
        with db:
            if db.execute("SELECT * FROM chunks ORDER BY id").fetchall() != rows:
                db.execute("DELETE FROM chunks_vec")
                db.execute("DELETE FROM chunks")
                db.executemany("INSERT INTO chunks VALUES (?, ?, ?, ?)", rows)
        print(f"상품 {len(originals)}개 · 조각 {len(rows)}개 · 최대 {max(len(r[3]) for r in rows)}자 · 원문 일치")


if __name__ == "__main__":
    main()
