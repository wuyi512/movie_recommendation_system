from config import (
    embedding_model,          # 文本嵌入模型（单例），将查询文本转为向量
    get_movie_collection,     # 获取 ChromaDB 电影集合，用于向量检索
    logger,
    reranker_model            # 重排序模型（单例），对召回结果重新打分
)
from .hybrid_recall import analyze_keywords, filter_movies_by_tags  # 中文关键词 -> 英文 tag 硬过滤


async def get_recommendations(
        query: str, n_results: int = 10,
        ) -> list[dict] | None:
    """
    根据查询文本推荐电影（混合召回）。

    流程：
        1. 中文 query → 解析关键字（子串匹配）→ 命中一组英文 tag 权重
        2. 对强命中 tag（权重≥0.8）做 OR 硬过滤，最多取 2 * n_results 个作为 tag 候选集
        3. 向量召回 top-n 作为向量候选集；tag 候选集 + 向量候选集 合并去重
        4. 若合并不足 n_results，向量召回扩大到 3 * n_results 再补齐
        5. Reranker 对全部候选项打分排序，按分数降序返回前 n_results 条

    Args:
        query:     用户输入的查询文本（自然语言描述，支持中文关键词）
        n_results: 最终返回数量，默认 10

    Returns:
        list[dict]: 按 reranker 分数降序排列的 [{"id": movie_id, "score": 分数}]
                    异常或召回不到任何东西返回 None
    """
    # --------- 1. 中文关键词分析 ---------
    kb = analyze_keywords(query)
    if kb.matched_keywords:
        logger.info(
            f"[Hybrid] 命中中文关键词 {kb.matched_keywords} -> "
            f"强标签 {kb.strong_tags}（权重>=0.8）"
        )

    # --------- 2. tag 硬过滤召回 ---------
    tag_hits: list[int] = []
    if kb.strong_tags:
        tag_hits = filter_movies_by_tags(kb.strong_tags, limit=max(n_results * 2, 20))
        logger.info(f"[Hybrid] tag-filter 召回 movie_id 数量: {len(tag_hits)}")

    # --------- 3. 向量召回（ChromaDB） ---------
    collection = get_movie_collection()
    query_embedding = embedding_model.encode(query)
    # 向量召回 n*2 条保底，后面和 tag_hits 合并；若 tag_hits 为空，就直接给向量召回要更多
    k_for_vector = max(n_results * 2, 20) if tag_hits else max(n_results * 3, 30)
    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=k_for_vector,
    )
    if results is None or not results.get("ids"):
        logger.error("ChromaDB 查询失败")
        return None

    # 调试日志（向量召回详情）
    ids_vec = results["ids"][0] or []
    docs_vec = results["documents"][0] or [] # type: ignore
    metas_vec = results["metadatas"][0] or [] # type: ignore
    dists_vec = results["distances"][0] or [] # type: ignore
    logger.debug(f"\n{'='*60}")
    logger.debug(f"[ChromaDB] 查询: {query}  k={k_for_vector}")
    logger.debug(f"[ChromaDB] IDs:       {ids_vec}")
    logger.debug(
        f"[ChromaDB] Distances: "
        f"{[f'{d:.4f}' for d in dists_vec]}"
    )
    logger.debug(
        f"[ChromaDB] Documents: "
        f"{[ (d[:80] + '...') if len(d) > 80 else d for d in docs_vec]}"
    )
    logger.debug(f"[ChromaDB] Metadatas: {metas_vec}")
    logger.debug(f"{'='*60}\n")

    # --------- 4. 合并去重 tag_hits + vector_hits ---------
    meta_by_id: dict[int, dict] = {}
    doc_by_id: dict[int, str] = {}

    # 先把 ChromaDB 的 movie id / meta / doc 按 id 建索引
    for meta, doc in zip(metas_vec, docs_vec):
        try:
            mid = int(meta["id"]) # type: ignore
        except Exception:
            continue
        meta_by_id.setdefault(mid, meta) # type: ignore
        doc_by_id.setdefault(mid, doc or "")

    # tag_hits 按 id 补充 meta/doc：tag_hits 不在向量召回里时，需要从空文档构造一个占位
    for mid in tag_hits:
        meta_by_id.setdefault(mid, {"id": mid})
        doc_by_id.setdefault(mid, "")

    # 若 tag_hits 为空或者总候选数量 < n_results，把向量召回 k 扩到 3*n_results
    if len(meta_by_id) < n_results and k_for_vector < n_results * 3:
        ext_results = collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results * 3,
        )
        if ext_results and ext_results.get("ids"):
            for meta, doc in zip(
                ext_results["metadatas"][0] or [], # type: ignore
                ext_results["documents"][0] or [], # type: ignore
            ):
                try:
                    mid = int(meta["id"]) # type: ignore
                except Exception:
                    continue
                meta_by_id.setdefault(mid, meta) # type: ignore
                doc_by_id.setdefault(mid, doc or "")

    # 最终候选：优先强 tag + 高权重，tag 命中数最多的排在前面；rerank 前保留原顺序即可
    ordered_ids = []
    # tag 命中的在前（按原顺序，通常是 count(tag match) desc）
    for mid in tag_hits:
        if mid not in ordered_ids:
            ordered_ids.append(mid)
    # 向量命中补在后面
    for meta in metas_vec:
        try:
            mid = int(meta["id"]) # type: ignore
        except Exception:
            continue
        if mid not in ordered_ids:
            ordered_ids.append(mid)

    logger.info(
        f"[Hybrid] 合并候选集：tag_hits={len(tag_hits)} + vector_hits="
        f"{len(metas_vec)} → 去重后 {len(ordered_ids)} 部"
    )

    # --------- 5. Reranker 重排序 ---------
    ordered_metas = [meta_by_id[mid] for mid in ordered_ids]
    ordered_docs = [doc_by_id[mid] for mid in ordered_ids]

    # 空文档用 title/director/tags meta 兜底拼一段文本给 reranker
    for i in range(len(ordered_docs)):
        if not ordered_docs[i]:
            m = ordered_metas[i] or {}
            pieces = [str(m.get(k, "")) for k in ("title", "director", "tags")]
            ordered_docs[i] = " ".join([p for p in pieces if p]) or "电影"

    scores = reranker_model.rerank(query=query, documents=ordered_docs)
    logger.debug(f"[Reranker] 打分结果 (n={len(scores)}): {[f'{s:.4f}' for s in scores]}")

    ranked = sorted(
        zip(ordered_metas, scores),
        key=lambda x: x[1],
        reverse=True,
    )
    logger.debug(
        f"[Reranker] 排序结果: {[f'{score:.4f}' for _, score in ranked[:n_results]]}"
    )

    return [
        {"id": int(meta["id"]), "score": float(score)}
        for meta, score in ranked[:n_results]
    ]
