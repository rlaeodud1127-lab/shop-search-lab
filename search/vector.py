"""미션 3. 문서 임베딩은 한 번만 만들고 질문만 새로 인코딩한다."""
import sys
from contextlib import closing
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from db.connect import connect


@lru_cache(maxsize=1)
def model():
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(min(4, torch.get_num_threads()))
    local = ROOT / ".venv" / "e5"
    source = str(local) if (local / "model.safetensors").exists() else "dragonkue/multilingual-e5-small-ko"
    encoder = SentenceTransformer(source, device="cpu")
    return encoder.float()


def encode(texts):
    return model().encode(texts, normalize_embeddings=True, show_progress_bar=False).astype("float32")


def build_index():
    with closing(connect()) as db:
        missing = db.execute("""SELECT c.id, c.body FROM chunks c LEFT JOIN chunks_vec v
                                ON v.rowid = c.id WHERE v.rowid IS NULL ORDER BY c.id""").fetchall()
        if missing:
            vectors = encode(["passage: " + body for _, body in missing])
            with db:
                db.executemany("INSERT INTO chunks_vec(rowid, embedding) VALUES (?, ?)",
                               [(row[0], v.tobytes()) for row, v in zip(missing, vectors)])
        print("새 벡터", len(missing), "· 전체", db.execute("SELECT count(*) FROM chunks_vec").fetchone()[0])


def ranked(query: str):
    """각 상품에서 질문에 가장 가까운 조각 하나만 남긴다."""
    embedding = encode(["query: " + query])[0].tobytes()
    with closing(connect()) as db:
        count = db.execute("SELECT count(*) FROM chunks").fetchone()[0]
        rows = db.execute("""SELECT c.product_id, v.distance FROM chunks_vec v
                             JOIN chunks c ON c.id = v.rowid
                             WHERE v.embedding MATCH ? AND k = ? ORDER BY v.distance""",
                          (embedding, count))
        distances = {}
        for pid, distance in rows:
            distances.setdefault(pid, distance)
        return distances


def search(query: str, k: int = 5) -> list[str]:
    if not query.strip() or k <= 0:
        return []
    return list(ranked(query))[:k]


if __name__ == "__main__":
    build_index()
