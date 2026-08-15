"""
召回对比：三种方法各返回 Top-10 电影，含标签明细
- embedding 缓存到 database/ 下，首次运行编码后后续秒出
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# 路径设置
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

QWEN_SCRIPTS = PROJECT_ROOT / "models" / "Qwen3-VL-Embedding-2B" / "scripts"
sys.path.insert(0, str(QWEN_SCRIPTS))

os.environ["SQLALCHEMY_WARN_20"] = "0"

CACHE_DIR = PROJECT_ROOT / "database"
CACHE_MINILM = CACHE_DIR / "exp_minilm_embs.npz"
CACHE_QWEN = CACHE_DIR / "exp_qwen_embs.npz"
CACHE_IDS = CACHE_DIR / "exp_movie_ids.json"

# ---------------------------------------------------------------------------
# 测试 Query 列表（保持和实验一致）
# ---------------------------------------------------------------------------
TEST_QUERIES: list[dict] = [
    {"query": "科幻", "label": "科幻(中文)",
     "relevant_tags": {
        "Sci-Fi", "Space Sci-Fi", "Sci-Fi Epic", "Cyberpunk",
        "Artificial Intelligence", "Time Travel", "Dystopian Sci-Fi",
        "Alien Invasion", "Mecha", "Steampunk"}},
    {"query": "Sci-Fi", "label": "Sci-Fi(英文)",
     "relevant_tags": {
        "Sci-Fi", "Space Sci-Fi", "Sci-Fi Epic", "Cyberpunk",
        "Artificial Intelligence", "Time Travel", "Dystopian Sci-Fi",
        "Alien Invasion", "Mecha", "Steampunk"}},
    {"query": "爱情", "label": "爱情(中文)",
     "relevant_tags": {
        "Romance", "Romantic Comedy", "Romantic Epic",
        "Feel-Good Romance", "Tragic Romance", "Dark Romance",
        "Holiday Romance", "Teen Romance", "Steamy Romance"}},
    {"query": "Romance", "label": "Romance(英文)",
     "relevant_tags": {
        "Romance", "Romantic Comedy", "Romantic Epic",
        "Feel-Good Romance", "Tragic Romance", "Dark Romance",
        "Holiday Romance", "Teen Romance", "Steamy Romance"}},
    {"query": "动作", "label": "动作(中文)",
     "relevant_tags": {
        "Action", "Action Epic", "Car Action",
        "Martial Arts", "Kung Fu", "Wuxia"}},
    {"query": "Action", "label": "Action(英文)",
     "relevant_tags": {
        "Action", "Action Epic", "Car Action",
        "Martial Arts", "Kung Fu", "Wuxia"}},
    {"query": "恐怖", "label": "恐怖(中文)",
     "relevant_tags": {
        "Horror", "Zombie Horror", "Vampire Horror", "Witch Horror",
        "Psychological Horror", "Supernatural Horror", "Monster Horror",
        "Splatter Horror", "Slasher Horror", "Body Horror",
        "Folk Horror", "B-Horror"}},
    {"query": "喜剧", "label": "喜剧(中文)",
     "relevant_tags": {
        "Comedy", "Romantic Comedy", "Dark Comedy", "Teen Comedy",
        "Slapstick", "Parody", "Farce", "Quirky Comedy",
        "Screwball Comedy", "Raunchy Comedy", "High-Concept Comedy",
        "Buddy Comedy", "Sketch Comedy"}},
]

TOP_K = 10


# ---------------------------------------------------------------------------
# 数据加载
# ---------------------------------------------------------------------------
def load_movies(db_path: str) -> dict[int, dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, title, director, stars, description, summary FROM movies")
    movies: dict[int, dict] = {}
    for row in cur.fetchall():
        movies[row["id"]] = {
            "id": row["id"],
            "title": row["title"] or "",
            "director": row["director"] or "",
            "stars": row["stars"] or "",
            "description": row["description"] or "",
            "summary": row["summary"] or "",
            "tags": set(),
        }
    cur.execute("SELECT mt.movie_id, t.name FROM movie_tags mt JOIN tags t ON t.id = mt.tag_id")
    for row in cur.fetchall():
        mid = row["movie_id"]
        if mid in movies:
            movies[mid]["tags"].add(row["name"])
    conn.close()
    return movies


def build_movie_text(m: dict) -> str:
    parts = [m["title"], m["director"], m["stars"], m["description"], m["summary"], " ".join(m["tags"])]
    return " ".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# 方法
# ---------------------------------------------------------------------------
def keyword_match(query: str, movies: dict[int, dict], top_k: int) -> list[int]:
    keywords = set()
    for kw in re.split(r"[\s,，。、]+", query.lower()):
        if not kw:
            continue
        keywords.add(kw)
        if len(kw) > 1:
            keywords.update(list(kw))
    results: list[tuple[int, float]] = []
    for mid, m in movies.items():
        text = (m["title"] + " " + m["description"]).lower()
        hits = sum(1 for kw in keywords if kw in text)
        score = hits / max(len(keywords), 1)
        if score > 0:
            results.append((mid, score))
    results.sort(key=lambda x: x[1], reverse=True)
    return [mid for mid, _ in results[:top_k]]


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main():
    db_path = str(PROJECT_ROOT / "database" / "movie_recommendation.db")
    res_dir = PROJECT_ROOT / "res"
    res_dir.mkdir(exist_ok=True)
    CACHE_DIR.mkdir(exist_ok=True)

    movies = load_movies(db_path)
    print(f"[SQLite] {len(movies)} 部电影")

    movie_ids = sorted(movies.keys())
    movie_texts = [build_movie_text(movies[mid]) for mid in movie_ids]

    # --- 加载 MiniLM + 编码（带缓存）---
    from sentence_transformers import SentenceTransformer
    from modelscope import snapshot_download

    if CACHE_MINILM.exists() and CACHE_IDS.exists():
        print(f"[Cache] 加载 MiniLM embedding 缓存: {CACHE_MINILM.name}")
        cached_ids = json.loads(CACHE_IDS.read_text(encoding="utf-8"))
        assert cached_ids == movie_ids, "movie_ids 与缓存不一致，将重新编码"
        with np.load(CACHE_MINILM) as data:
            minilm_doc_embs = data["embs"]
        minilm = None  # 复用缓存
    else:
        print("[Model] 加载 MiniLM ...")
        minilm_local = snapshot_download("sentence-transformers/all-MiniLM-L6-v2")
        minilm = SentenceTransformer(minilm_local, device="cpu")
        print("[MiniLM] 编码全部电影 ...")
        t0 = time.time()
        minilm_doc_embs = minilm.encode(
            movie_texts, normalize_embeddings=True,
            show_progress_bar=True, batch_size=64,
        )
        print(f"[MiniLM] 完成 ({time.time()-t0:.1f}s)")
        np.savez(CACHE_MINILM, embs=minilm_doc_embs)
        CACHE_IDS.write_text(json.dumps(movie_ids), encoding="utf-8")

    # --- 加载 Qwen3-VL + 编码（带缓存）---
    if CACHE_QWEN.exists() and CACHE_IDS.exists():
        print(f"[Cache] 加载 Qwen3-VL embedding 缓存: {CACHE_QWEN.name}")
        cached_ids = json.loads(CACHE_IDS.read_text(encoding="utf-8"))
        assert cached_ids == movie_ids
        with np.load(CACHE_QWEN) as data:
            qwen_doc_embs = data["embs"]
        qwen_embedder = None
    else:
        print("[Model] 加载 Qwen3-VL-Embedding-2B ...")
        from qwen3_vl_embedding import Qwen3VLEmbedder
        qwen_embedder = Qwen3VLEmbedder(
            model_name_or_path=str(PROJECT_ROOT / "models" / "Qwen3-VL-Embedding-2B"),
            max_length=8192,
        )
        print("[Qwen3-VL] 编码全部电影 ...")
        t0 = time.time()
        qwen_doc_embs_list = []
        BATCH = 8
        doc_instruction = "Represent the movie document for retrieval."
        for i in range(0, len(movie_texts), BATCH):
            batch_texts = movie_texts[i:i + BATCH]
            inputs = [{"text": t, "instruction": doc_instruction} for t in batch_texts]
            embs = qwen_embedder.process(inputs, normalize=True)
            qwen_doc_embs_list.append(embs.float().cpu().numpy())
            if (i // BATCH) % 10 == 0:
                print(f"  进度: {i}/{len(movie_texts)}")
        qwen_doc_embs = np.vstack(qwen_doc_embs_list)
        print(f"[Qwen3-VL] 完成 ({time.time()-t0:.1f}s)")
        np.savez(CACHE_QWEN, embs=qwen_doc_embs)
        if not CACHE_IDS.exists():
            CACHE_IDS.write_text(json.dumps(movie_ids), encoding="utf-8")

    # --- 加载模型（query 编码用）---
    if minilm is None:
        minilm_local = snapshot_download("sentence-transformers/all-MiniLM-L6-v2")
        minilm = SentenceTransformer(minilm_local, device="cpu")
    if qwen_embedder is None:
        from qwen3_vl_embedding import Qwen3VLEmbedder
        qwen_embedder = Qwen3VLEmbedder(
            model_name_or_path=str(PROJECT_ROOT / "models" / "Qwen3-VL-Embedding-2B"),
            max_length=8192,
        )

    print("\n" + "=" * 90)
    print(f"开始 Top-{TOP_K} 对比，共 {len(TEST_QUERIES)} 个 Query")
    print("=" * 90)

    all_results = []
    query_instruction = "Given a query, retrieve relevant movie documents."

    for tq in TEST_QUERIES:
        query = tq["query"]
        label = tq["label"]
        relevant = tq["relevant_tags"]

        # --- 1. 关键词 ---
        kw_ids = keyword_match(query, movies, top_k=TOP_K)

        # --- 2. MiniLM ---
        q_emb_mini = minilm.encode([query], normalize_embeddings=True)[0]
        mini_scores = minilm_doc_embs @ q_emb_mini
        mini_idx = np.argsort(mini_scores)[::-1][:TOP_K]
        mini_ids = [movie_ids[i] for i in mini_idx]
        mini_scores_top = [float(mini_scores[i]) for i in mini_idx]

        # --- 3. Qwen3-VL ---
        q_inputs = [{"text": query, "instruction": query_instruction}]
        q_emb_qwen = qwen_embedder.process(q_inputs, normalize=True).float().cpu().numpy()[0]
        qwen_scores = qwen_doc_embs @ q_emb_qwen
        qwen_idx = np.argsort(qwen_scores)[::-1][:TOP_K]
        qwen_ids = [movie_ids[i] for i in qwen_idx]
        qwen_scores_top = [float(qwen_scores[i]) for i in qwen_idx]

        # --- 打印 ---
        print(f"\n{'#'*90}")
        print(f"Query: '{query}'  ({label})")
        print(f"Relevant tags: {', '.join(sorted(relevant))}")
        print(f"{'#'*90}")

        for (method_name, method_ids, method_scores) in [
            ("关键词匹配", kw_ids, [None] * len(kw_ids) + [None] * (TOP_K - len(kw_ids))),
            ("MiniLM", mini_ids, mini_scores_top),
            ("Qwen3-VL", qwen_ids, qwen_scores_top),
        ]:
            hits = 0
            lines = []
            lines.append(f"\n  ┌─ {method_name} Top-{TOP_K}")
            lines.append(f"  │ {'rank':>4}  {'ID':>5}  {'命中':<2}  {'标题':<50}  命中标签")
            lines.append(f"  │ {'-'*4}  {'-'*5}  {'-'*2}  {'-'*50}  {'-'*30}")
            for r in range(TOP_K):
                if r >= len(method_ids):
                    lines.append(f"  │ {r+1:>4}  {'--':>5}  {'--':<2}  {'(无结果)':<50}  ")
                    continue
                mid = method_ids[r]
                m = movies.get(mid, {})
                matched = m.get("tags", set()) & relevant
                if matched:
                    hits += 1
                mark = "Y" if matched else "-"
                title = (m.get("title", "?")[:48] + (m.get("title", "?")[48:] and "…"))
                tag_str = ",".join(sorted(matched)) if matched else "(无)"
                score_str = f" ({method_scores[r]:.3f})" if method_scores[r] is not None else ""
                lines.append(f"  │ {r+1:>4}  {mid:>5}  {mark:<2}  {title:<50}{score_str}  {tag_str}")
            lines.append(f"  │ 命中统计: {hits}/{TOP_K}  ({hits/TOP_K:.0%})")
            lines.append(f"  └{'─'*100}")
            print("\n".join(lines))

        all_results.append({
            "query": query,
            "label": label,
            "relevant_tags": sorted(relevant),
            "keyword": _build_detail(kw_ids, movies, relevant, None, TOP_K),
            "minilm": _build_detail(mini_ids, movies, relevant, mini_scores_top, TOP_K),
            "qwen3vl": _build_detail(qwen_ids, movies, relevant, qwen_scores_top, TOP_K),
        })

    # --- 保存 JSON ---
    out_json = res_dir / "recall_top10.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n[Output] JSON 已保存: {out_json}")

    # --- 汇总 Top-10 精确率 ---
    print(f"\n{'='*90}")
    print(f"Top-{TOP_K} 汇总精确率")
    print(f"{'='*90}")
    n = len(all_results)
    for m_idx, name in enumerate(["关键词匹配", "MiniLM", "Qwen3-VL"]):
        key = ["keyword", "minilm", "qwen3vl"][m_idx]
        total = sum(r[key]["hits"] for r in all_results)
        avg = total / (n * TOP_K)
        print(f"  {name:<20} 命中 {total:>3}/{n*TOP_K:<3}  平均精确率 {avg:.1%}")


def _build_detail(ids: list[int], movies: dict, relevant: set, scores, top_k: int) -> dict:
    hits = 0
    items = []
    for r in range(top_k):
        if r >= len(ids):
            items.append({"rank": r + 1, "hit": False, "matched_tags": [], "score": None})
            continue
        mid = ids[r]
        m = movies.get(mid, {})
        matched = sorted(m.get("tags", set()) & relevant)
        if matched:
            hits += 1
        items.append({
            "rank": r + 1,
            "movie_id": mid,
            "title": m.get("title", "?"),
            "hit": bool(matched),
            "matched_tags": matched,
            "all_tags": sorted(m.get("tags", set())),
            "score": scores[r] if scores and r < len(scores) else None,
        })
    return {"hits": hits, "precision": hits / top_k, "items": items}


if __name__ == "__main__":
    main()
