# =============================================================================
# 标准库导入
# =============================================================================
from pathlib import Path

# =============================================================================
# 第三方库导入
# =============================================================================
# Pillow: 图像处理，用于加载海报图片生成向量
from PIL import Image
# SQLAlchemy: ORM 查询，从数据库读取电影、标签数据
from sqlalchemy import select
# LangChain: 文档对象和文本分割器
from langchain_core.documents import Document
from langchain_text_splitters.character import RecursiveCharacterTextSplitter

# =============================================================================
# 项目模块导入
# =============================================================================
from config import (
    embedding_model,        # 文本/图像嵌入模型（如 CLIP）
    get_movie_collection,   # 获取 ChromaDB 电影集合
    SessionLocal,
    logger,
    get_chroma_client, # 获取 ChromaDB 客户端函数
)
from schemas import Movie, Tag, MovieTag   # ORM 数据模型
from utils import get_project_root         # 获取项目根目录

# =============================================================================
# 路径常量
# =============================================================================
# 海报图片本地存储目录
poster_path = get_project_root() / "database" / "poster"

def get_movie_info() -> list[Document]:
    """从数据库读取所有电影数据，构建 LangChain Document 列表

    使用一次 SQL JOIN 把电影 + tag 名全部查出来（避免 N+1 单查询）。

    每个 Document 的 page_content 由以下字段拼接而成：
        - 标题 (title)
        - 导演 (director)
        - 主演 (stars)
        - 简介 (description)
        - 摘要 (summary)
        - 标签名称列表 (tags)

    metadata 中包含：
        - id: 电影 ID
        - tags: 标签名称列表（逗号分隔字符串）
        - poster_local_path: 海报本地路径
    """
    with SessionLocal() as session:
        # 一次查询把电影+标签全部 JOIN 出来
        # （使用 LEFT JOIN 保证一部电影都没有标签时也能返回）
        rows = session.execute(
            select(
                Movie.id,
                Movie.title,
                Movie.director,
                Movie.stars,
                Movie.description,
                Movie.summary,
                Movie.poster_local_path,
                Tag.name.label("tag_name"),
            )
            .select_from(Movie)
            .join(MovieTag, MovieTag.movie_id == Movie.id, isouter=True)
            .join(Tag, Tag.id == MovieTag.tag_id, isouter=True)
            .order_by(Movie.id.asc())
        ).all()

    movies_by_id: dict[int, dict] = {}
    ordered_ids: list[int] = []
    for mid, title, director, stars, desc, summary, poster, tag_name in rows:
        item = movies_by_id.get(mid)
        if item is None:
            item = {
                "title": title,
                "director": director,
                "stars": stars,
                "description": desc,
                "summary": summary,
                "poster_local_path": poster or "",
                "tag_names": [],
            }
            movies_by_id[mid] = item
            ordered_ids.append(mid)
        if tag_name:
            item["tag_names"].append(tag_name)

    documents: list[Document] = []
    for mid in ordered_ids:
        m = movies_by_id[mid]
        tag_names: list[str] = m["tag_names"]
        page_parts = [
            m["title"] or "",
            m["director"] or "",
            m["stars"] or "",
            m["description"] or "",
            m["summary"] or "",
            " ".join(tag_names),
        ]
        document = Document(
            page_content=" ".join(p for p in page_parts if p),
            metadata={
                "id": mid,
                "tags": ", ".join(tag_names) if tag_names else "",
                "poster_local_path": m["poster_local_path"],
            },
        )
        documents.append(document)
    return documents


def split_documents(documents: list[Document]) -> list[Document]:
    """对文档进行文本切分，生成更小的语义块

    使用递归字符分割器，按优先级依次在换行符、句号、英文句点、空格处分割。
    每个 chunk 最大 500 字符，相邻 chunk 之间重叠 50 字符，保证语义连贯性。
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,     # 每个文本块的最大长度
        chunk_overlap=50,   # 相邻块之间的重叠字符数
        separators=["\n", "。", ".", " "],  # 分割优先级（从高到低）
    )
    return text_splitter.split_documents(documents)


def add_documents_to_chroma(documents: list[Document]) -> None:
    """将文档向量化并存入 ChromaDB 向量数据库（batch 编码版，比逐条 encode 快 1~2 数量级）。

    分为两个阶段：
    1. 文本向量化：所有 text chunk 按 64 条一组 batch encode
    2. 海报向量化：全部海报图片一次 batch encode
    之后统一一次写入 ChromaDB。
    """
    collection = get_movie_collection()

    texts: list[str] = []
    metadatas: list[dict] = []
    ids: list[str] = []
    for i, doc in enumerate(documents):
        texts.append(doc.page_content)
        metadatas.append(doc.metadata)
        ids.append(f"movie_{doc.metadata['id']}_chunk_{i}")

    # ---- 第一阶段：文本 batch encode ----
    BATCH = 64
    embeddings: list[list[float]] = []
    if texts:
        try:
            for i in range(0, len(texts), BATCH):
                embs = embedding_model.encode(texts[i : i + BATCH]).tolist()
                embeddings.extend(embs)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[chroma] 文本 batch 编码失败，降级逐条：{exc}")
            embeddings = [
                embedding_model.encode([t])[0].tolist() for t in texts
            ]
    logger.info(f"[chroma] 文本编码完成：{len(texts)} chunks")

    # ---- 第二阶段：海报图片 batch encode ----
    added_posters: set[int] = set()
    poster_rows: list[tuple[int, str, object]] = []  # (movie_id, local_path, PIL.Image)
    for doc in documents:
        mid = doc.metadata["id"]
        if mid in added_posters:
            continue
        added_posters.add(mid)
        local_path = doc.metadata.get("poster_local_path")
        if not local_path or not Path(local_path).exists():
            continue
        try:
            poster_rows.append((mid, local_path, Image.open(local_path).convert("RGB")))
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[chroma] 海报读取失败 movie_id={mid}: {exc}")

    if poster_rows:
        try:
            poster_embs = embedding_model.encode(
                [row[2] for row in poster_rows]
            ).tolist()
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[chroma] 海报 batch 编码失败，降级逐条：{exc}")
            poster_embs = []
            for _, _, img in poster_rows:
                try:
                    poster_embs.append(embedding_model.encode([img])[0].tolist())
                except Exception as exc2:  # noqa: BLE001
                    logger.warning(f"[chroma] 海报编码失败：{exc2}")
                    poster_embs.append(None)
        for (mid, local_path, _), emb in zip(poster_rows, poster_embs):
            if emb is None:
                continue
            embeddings.append(emb)
            texts.append("")
            metadatas.append({
                "id": mid,
                "type": "poster",
                "poster_local_path": local_path,
            })
            ids.append(f"movie_{mid}_poster")
    logger.info(f"[chroma] 海报编码完成：{len(poster_rows)} 部电影")

    # 批量写入 ChromaDB
    collection.add(
        documents=texts,
        embeddings=embeddings, # type: ignore
        metadatas=metadatas, # type: ignore
        ids=ids,
    )
    logger.info(f"[chroma] 写入完成：{len(ids)} 条向量")


def movie_to_chroma(force: bool = False) -> None:
    """主入口函数：将电影数据导入 ChromaDB 向量数据库

    完整流程：
    1. 检查 ChromaDB 是否已有数据，有则跳过（force=True 可强制重建）
    2. force=True 时，先清空原 collection（必要时整个删除），再重新写入
    3. 从 SQLite 数据库读取所有电影信息（文本 + 标签）
    4. 对文本进行分割，生成语义块
    5. 将文本块和海报图片分别向量化，存入 ChromaDB

    Args:
        force: 是否强制重建，即使 ChromaDB 已有数据
    """
    logger.info("开始将电影数据导入到 ChromaDB")

    collection = get_movie_collection()
    existing_count = collection.count()

    collection_deleted = False
    if force and existing_count > 0:
        logger.info(f"[force] 清空 ChromaDB：原有 {existing_count} 条")
        try:
            all_ids = collection.get(include=[])["ids"] or []
            for i in range(0, len(all_ids), 5000):
                collection.delete(ids=all_ids[i : i + 5000])
            remaining = collection.count()
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[force] 按 id 批量删除失败，将直接删整个 collection：{exc}")
            remaining = existing_count
        if remaining > 0:
            client = get_chroma_client()
            collection_name = config_manager.get(CHROMA_COLLECTION_NAME)  # type: ignore
            try:
                client.delete_collection(collection_name)
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"[force] 删除 collection 失败，忽略：{exc}")
            collection_deleted = True

    if not force and existing_count > 0 and not collection_deleted:
        logger.info(f"ChromaDB 已有 {existing_count} 条向量数据，跳过导入")
        return

    # 如果 collection 被删了，重新 get_or_create 一个
    if collection_deleted:
        collection = get_movie_collection()

    # 步骤1：从数据库获取电影信息，构建 Document 列表
    documents = get_movie_info()
    # 步骤2：文本分割，生成小粒度的语义块
    documents = split_documents(documents)
    # 步骤3：向量化并存入 ChromaDB（add_documents_to_chroma 内部会调 get_movie_collection()，新建时也没问题）
    add_documents_to_chroma(documents)

if __name__ == "__main__":
    movie_to_chroma()