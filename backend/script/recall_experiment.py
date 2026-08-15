"""
召回对比实验：关键词匹配 vs MiniLM 向量召回 vs Qwen3-VL 向量召回

不启动 FastAPI 服务，不启动前端，直接连接 SQLite 运行。
- 关键词匹配：简单文本匹配（无 Embedding）
- MiniLM：all-MiniLM-L6-v2（384 维，英文为主）
- Qwen3-VL：Qwen3-VL-Embedding-2B（2048 维，多语言），使用官方 Qwen3VLEmbedder 正确编码

结果输出到项目根目录 res/ 文件夹。

用法:
    conda run -n movie-rec python backend/script/recall_experiment.py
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

# Qwen3-VL 模型 scripts 目录（导入 Qwen3VLEmbedder）
QWEN_SCRIPTS = PROJECT_ROOT / "models" / "Qwen3-VL-Embedding-2B" / "scripts"
sys.path.insert(0, str(QWEN_SCRIPTS))

os.environ["SQLALCHEMY_WARN_20"] = "0"

# ---------------------------------------------------------------------------
# 测试 Query（中英文对照，覆盖多个类型）
# ---------------------------------------------------------------------------
TEST_QUERIES: list[dict] = [
    {
        "query": "科幻",
        "label": "科幻(中文)",
        "relevant_tags": {
            "Sci-Fi", "Space Sci-Fi", "Sci-Fi Epic", "Cyberpunk",
            "Artificial Intelligence", "Time Travel", "Dystopian Sci-Fi",
            "Alien Invasion", "Mecha", "Steampunk",
        },
    },
    {
        "query": "Sci-Fi",
        "label": "Sci-Fi(英文)",
        "relevant_tags": {
            "Sci-Fi", "Space Sci-Fi", "Sci-Fi Epic", "Cyberpunk",
            "Artificial Intelligence", "Time Travel", "Dystopian Sci-Fi",
            "Alien Invasion", "Mecha", "Steampunk",
        },
    },
    {
        "query": "爱情",
        "label": "爱情(中文)",
        "relevant_tags": {
            "Romance", "Romantic Comedy", "Romantic Epic",
            "Feel-Good Romance", "Tragic Romance", "Dark Romance",
            "Holiday Romance", "Teen Romance", "Steamy Romance",
        },
    },
    {
        "query": "Romance",
        "label": "Romance(英文)",
        "relevant_tags": {
            "Romance", "Romantic Comedy", "Romantic Epic",
            "Feel-Good Romance", "Tragic Romance", "Dark Romance",
            "Holiday Romance", "Teen Romance", "Steamy Romance",
        },
    },
    {
        "query": "动作",
        "label": "动作(中文)",
        "relevant_tags": {
            "Action", "Action Epic", "Car Action",
            "Martial Arts", "Kung Fu", "Wuxia",
        },
    },
    {
        "query": "Action",
        "label": "Action(英文)",
        "relevant_tags": {
            "Action", "Action Epic", "Car Action",
            "Martial Arts", "Kung Fu", "Wuxia",
        },
    },
    {
        "query": "恐怖",
        "label": "恐怖(中文)",
        "relevant_tags": {
            "Horror", "Zombie Horror", "Vampire Horror", "Witch Horror",
            "Psychological Horror", "Supernatural Horror", "Monster Horror",
            "Splatter Horror", "Slasher Horror", "Body Horror",
            "Folk Horror", "B-Horror",
        },
    },
    {
        "query": "喜剧",
        "label": "喜剧(中文)",
        "relevant_tags": {
            "Comedy", "Romantic Comedy", "Dark Comedy", "Teen Comedy",
            "Slapstick", "Parody", "Farce", "Quirky Comedy",
            "Screwball Comedy", "Raunchy Comedy", "High-Concept Comedy",
            "Buddy Comedy", "Sketch Comedy",
        },
    },
]

TOP_K = 5


# ---------------------------------------------------------------------------
# 1. 从 SQLite 读取全部电影 + 标签
# ---------------------------------------------------------------------------
def load_movies(db_path: str) -> dict[int, dict]:
    """返回 {movie_id: {title, director, stars, description, summary, tags: set[str]}}"""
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

    cur.execute(
        "SELECT mt.movie_id, t.name FROM movie_tags mt JOIN tags t ON t.id = mt.tag_id"
    )
    for row in cur.fetchall():
        mid = row["movie_id"]
        if mid in movies:
            movies[mid]["tags"].add(row["name"])

    conn.close()
    print(f"[SQLite] 加载 {len(movies)} 部电影")
    return movies


def build_movie_text(m: dict) -> str:
    """拼接电影全文（和 movie_to_chroma.py 保持一致）"""
    parts = [
        m["title"], m["director"], m["stars"],
        m["description"], m["summary"],
        " ".join(m["tags"]),
    ]
    return " ".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# 2. 关键词匹配（模拟"无 Embedding"基线）
# ---------------------------------------------------------------------------
def keyword_match(query: str, movies: dict[int, dict], top_k: int = 5) -> list[int]:
    """简单分词匹配：query 分词后在 title + description 中命中计分"""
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
# 3. 评估
# ---------------------------------------------------------------------------
def evaluate(movie_ids: list[int], movies: dict[int, dict], relevant_tags: set[str]) -> int:
    """返回 Top-K 中有多少部电影拥有相关标签"""
    hit = 0
    for mid in movie_ids:
        m = movies.get(mid)
        if m and m["tags"] & relevant_tags:
            hit += 1
    return hit


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("召回对比实验：关键词 vs MiniLM vs Qwen3-VL")
    print("=" * 60)

    db_path = str(PROJECT_ROOT / "database" / "movie_recommendation.db")
    res_dir = PROJECT_ROOT / "res"
    res_dir.mkdir(exist_ok=True)

    # --- 加载数据 ---
    movies = load_movies(db_path)
    movie_ids = sorted(movies.keys())
    movie_texts = [build_movie_text(movies[mid]) for mid in movie_ids]

    # --- 加载 MiniLM ---
    print("\n[Model] 加载 all-MiniLM-L6-v2 (ModelScope) ...")
    t0 = time.time()
    from sentence_transformers import SentenceTransformer
    from modelscope import snapshot_download
    minilm_local = snapshot_download("sentence-transformers/all-MiniLM-L6-v2")
    minilm = SentenceTransformer(minilm_local, device="cpu")
    print(f"[Model] MiniLM 加载完成 ({time.time() - t0:.1f}s)")

    # --- 加载 Qwen3-VL Embedding（使用官方 Qwen3VLEmbedder）---
    print("[Model] 加载 Qwen3-VL-Embedding-2B (Qwen3VLEmbedder) ...")
    t0 = time.time()
    from qwen3_vl_embedding import Qwen3VLEmbedder
    import torch
    qwen_model_path = str(PROJECT_ROOT / "models" / "Qwen3-VL-Embedding-2B")
    qwen_embedder = Qwen3VLEmbedder(
        model_name_or_path=qwen_model_path,
        max_length=8192,
    )
    print(f"[Model] Qwen3-VL 加载完成 ({time.time() - t0:.1f}s)")

    # --- 预计算 MiniLM 全部电影向量 ---
    print("\n[MiniLM] 编码全部电影文本 ...")
    t0 = time.time()
    minilm_doc_embs = minilm.encode(
        movie_texts, normalize_embeddings=True,
        show_progress_bar=True, batch_size=64,
    )
    print(f"[MiniLM] 编码完成 ({time.time() - t0:.1f}s), shape={minilm_doc_embs.shape}")

    # --- 预计算 Qwen3-VL 全部电影向量 ---
    print("\n[Qwen3-VL] 编码全部电影文本 ...")
    t0 = time.time()
    qwen_doc_embs_list = []
    BATCH = 8
    doc_instruction = "Represent the movie document for retrieval."
    for i in range(0, len(movie_texts), BATCH):
        batch_texts = movie_texts[i:i + BATCH]
        inputs = [{"text": t, "instruction": doc_instruction} for t in batch_texts]
        embs = qwen_embedder.process(inputs, normalize=True)  # (B, 2048)
        qwen_doc_embs_list.append(embs.float().cpu().numpy())
        if (i // BATCH) % 10 == 0:
            print(f"  进度: {i}/{len(movie_texts)}")
    qwen_doc_embs = np.vstack(qwen_doc_embs_list)
    print(f"[Qwen3-VL] 编码完成 ({time.time() - t0:.1f}s), shape={qwen_doc_embs.shape}")

    # --- 运行测试 ---
    results: list[dict] = []
    print(f"\n{'='*60}")
    print(f"开始测试 {len(TEST_QUERIES)} 个 Query，每方法取 Top-{TOP_K}")
    print(f"{'='*60}")

    query_instruction = "Given a query, retrieve relevant movie documents."

    for tq in TEST_QUERIES:
        query = tq["query"]
        relevant = tq["relevant_tags"]
        print(f"\n--- Query: '{query}' ({tq['label']}) ---")

        # 1) 关键词匹配
        kw_ids = keyword_match(query, movies, top_k=TOP_K)
        kw_hits = evaluate(kw_ids, movies, relevant)

        # 2) MiniLM
        q_emb_minilm = minilm.encode([query], normalize_embeddings=True)[0]
        scores_minilm = minilm_doc_embs @ q_emb_minilm
        top_idx = np.argsort(scores_minilm)[::-1][:TOP_K]
        minilm_ids = [movie_ids[i] for i in top_idx]
        minilm_hits = evaluate(minilm_ids, movies, relevant)

        # 3) Qwen3-VL (Qwen3VLEmbedder)
        q_inputs = [{"text": query, "instruction": query_instruction}]
        q_emb_qwen = qwen_embedder.process(q_inputs, normalize=True).float().cpu().numpy()[0]
        scores_qwen = qwen_doc_embs @ q_emb_qwen
        top_idx_q = np.argsort(scores_qwen)[::-1][:TOP_K]
        qwen_ids = [movie_ids[i] for i in top_idx_q]
        qwen_hits = evaluate(qwen_ids, movies, relevant)

        # 打印详情
        def fmt(ids: list[int]) -> str:
            parts = []
            for mid in ids:
                m = movies.get(mid, {})
                title = m.get("title", "?")
                tags = m.get("tags", set())
                matched = tags & relevant
                mark = "Y" if matched else "N"
                parts.append(f"  [{mark}] {mid:>4} {title}  tags={','.join(sorted(matched)) if matched else 'N/A'}")
            return "\n".join(parts)

        print(f"\n  关键词 Top-{TOP_K} (命中 {kw_hits}/{TOP_K}):")
        print(fmt(kw_ids))
        print(f"\n  MiniLM Top-{TOP_K} (命中 {minilm_hits}/{TOP_K}):")
        print(fmt(minilm_ids))
        print(f"\n  Qwen3-VL Top-{TOP_K} (命中 {qwen_hits}/{TOP_K}):")
        print(fmt(qwen_ids))

        results.append({
            "query": query,
            "label": tq["label"],
            "relevant_tags": sorted(relevant),
            "keyword": {
                "hits": kw_hits,
                "precision": kw_hits / TOP_K,
                "movie_ids": kw_ids,
                "movie_titles": [movies.get(mid, {}).get("title", "?") for mid in kw_ids],
            },
            "minilm": {
                "hits": minilm_hits,
                "precision": minilm_hits / TOP_K,
                "movie_ids": minilm_ids,
                "movie_titles": [movies.get(mid, {}).get("title", "?") for mid in minilm_ids],
            },
            "qwen3vl": {
                "hits": qwen_hits,
                "precision": qwen_hits / TOP_K,
                "movie_ids": qwen_ids,
                "movie_titles": [movies.get(mid, {}).get("title", "?") for mid in qwen_ids],
            },
        })

    # --- 汇总统计 ---
    n = len(results)
    summary = {
        "method": ["keyword", "minilm", "qwen3vl"],
        "avg_precision": [
            sum(r["keyword"]["precision"] for r in results) / n,
            sum(r["minilm"]["precision"] for r in results) / n,
            sum(r["qwen3vl"]["precision"] for r in results) / n,
        ],
        "total_hits": [
            sum(r["keyword"]["hits"] for r in results),
            sum(r["minilm"]["hits"] for r in results),
            sum(r["qwen3vl"]["hits"] for r in results),
        ],
        "total_possible": n * TOP_K,
        "num_queries": n,
        "top_k": TOP_K,
    }

    # 中文/英文分开统计
    cn_results = [r for r in results if "中文" in r["label"]]
    en_results = [r for r in results if "英文" in r["label"]]
    if cn_results:
        summary["cn_avg_precision"] = [
            sum(r["keyword"]["precision"] for r in cn_results) / len(cn_results),
            sum(r["minilm"]["precision"] for r in cn_results) / len(cn_results),
            sum(r["qwen3vl"]["precision"] for r in cn_results) / len(cn_results),
        ]
    if en_results:
        summary["en_avg_precision"] = [
            sum(r["keyword"]["precision"] for r in en_results) / len(en_results),
            sum(r["minilm"]["precision"] for r in en_results) / len(en_results),
            sum(r["qwen3vl"]["precision"] for r in en_results) / len(en_results),
        ]

    # --- 保存 JSON ---
    json_path = res_dir / "recall_experiment.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "details": results}, f, ensure_ascii=False, indent=2)
    print(f"\n[Output] JSON 已保存: {json_path}")

    # --- 生成 Markdown 报告 ---
    md_lines = [
        "# 召回对比实验报告",
        "",
        "## 实验设计",
        "",
        "- 数据集: IMDB Top 950 Movies (950 部电影, 162 个标签)",
        f"- 测试 Query 数: {n}（中文 {len(cn_results)} + 英文 {len(en_results)}）",
        f"- 每方法取 Top-{TOP_K}",
        f"- 总可能命中数: {n * TOP_K}",
        "- 评估方式: 检查返回电影的标签是否与查询类型相关",
        "",
        "## 方法说明",
        "",
        "| 方法 | 模型 | 维度 | 池化方式 | 说明 |",
        "|------|------|------|---------|------|",
        "| 关键词匹配 | 无 | - | - | 简单文本分词匹配，无 ML |",
        "| MiniLM | all-MiniLM-L6-v2 | 384 | mean pooling | 英文为主，不支持中文 |",
        "| Qwen3-VL | Qwen3-VL-Embedding-2B | 2048 | last-token pooling | 多语言(30+)，Instruction-aware |",
        "",
        "## 汇总结果",
        "",
        "| 方法 | 总命中数 | 平均准确率 |",
        "|------|---------|-----------|",
        f"| 关键词匹配 | {summary['total_hits'][0]}/{summary['total_possible']} | {summary['avg_precision'][0]:.1%} |",
        f"| MiniLM (all-MiniLM-L6-v2) | {summary['total_hits'][1]}/{summary['total_possible']} | {summary['avg_precision'][1]:.1%} |",
        f"| Qwen3-VL (Qwen3-VL-Embedding-2B) | {summary['total_hits'][2]}/{summary['total_possible']} | {summary['avg_precision'][2]:.1%} |",
        "",
    ]

    if cn_results and en_results:
        md_lines.extend([
            "### 中文/英文 Query 分别统计",
            "",
            "| 方法 | 中文准确率 | 英文准确率 |",
            "|------|----------|----------|",
            f"| 关键词匹配 | {summary['cn_avg_precision'][0]:.1%} | {summary['en_avg_precision'][0]:.1%} |",
            f"| MiniLM | {summary['cn_avg_precision'][1]:.1%} | {summary['en_avg_precision'][1]:.1%} |",
            f"| Qwen3-VL | {summary['cn_avg_precision'][2]:.1%} | {summary['en_avg_precision'][2]:.1%} |",
            "",
        ])

    md_lines.extend([
        "## 各 Query 详情",
        "",
    ])

    for r in results:
        md_lines.append(f"### Query: '{r['query']}' ({r['label']})")
        md_lines.append("")
        md_lines.append(f"相关标签: {', '.join(r['relevant_tags'])}")
        md_lines.append("")

        for method, label in [("keyword", "关键词匹配"), ("minilm", "MiniLM"), ("qwen3vl", "Qwen3-VL")]:
            md_lines.append(f"**{label}** — 命中 {r[method]['hits']}/{TOP_K}")
            md_lines.append("")
            md_lines.append("| # | Movie ID | 标题 | 命中标签 |")
            md_lines.append("|---|----------|------|---------|")
            for i, (mid, title) in enumerate(zip(r[method]["movie_ids"], r[method]["movie_titles"])):
                m = movies.get(mid, {})
                matched = m.get("tags", set()) & set(r["relevant_tags"])
                mark = ",".join(sorted(matched)) if matched else "x"
                md_lines.append(f"| {i+1} | {mid} | {title} | {mark} |")
            md_lines.append("")

    md_path = res_dir / "recall_experiment.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"[Output] Markdown 报告已保存: {md_path}")

    # --- 控制台汇总 ---
    print(f"\n{'='*60}")
    print("实验汇总")
    print(f"{'='*60}")
    print(f"{'方法':<25} {'总命中':<12} {'平均准确率':<10}")
    print("-" * 47)
    for i, name in enumerate(["关键词匹配", "MiniLM (384维)", "Qwen3-VL (2048维)"]):
        print(f"{name:<25} {summary['total_hits'][i]}/{summary['total_possible']:<10} {summary['avg_precision'][i]:.1%}")
    if cn_results and en_results:
        print("-" * 47)
        print(f"{'中文 Query:':<25} {'关键词':>8} {'MiniLM':>8} {'Qwen3-VL':>8}")
        print(f"{'':<25} {summary['cn_avg_precision'][0]:>7.1%} {summary['cn_avg_precision'][1]:>7.1%} {summary['cn_avg_precision'][2]:>7.1%}")
        print(f"{'英文 Query:':<25} {'关键词':>8} {'MiniLM':>8} {'Qwen3-VL':>8}")
        print(f"{'':<25} {summary['en_avg_precision'][0]:>7.1%} {summary['en_avg_precision'][1]:>7.1%} {summary['en_avg_precision'][2]:>7.1%}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
