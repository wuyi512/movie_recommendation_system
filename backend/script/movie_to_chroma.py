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
    logger,           # SQLAlchemy 数据库会话工厂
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

    每个 Document 的 page_content 由以下字段拼接而成：
        - 标题 (title)
        - 导演 (director)
        - 主演 (stars)
        - 简介 (description)
        - 摘要 (summary)
        - 标签名称列表 (tags)

    metadata 中包含：
        - id: 电影 ID
        - tags: 标签名称列表
        - poster_local_path: 海报本地路径
    """
    documents = []
    with SessionLocal() as session:
        # 查询所有电影
        stmt_movie = select(Movie)
        movies = session.execute(stmt_movie).scalars().all()

        for movie in movies:
            # 查询当前电影的所有标签关联
            stmt_movie_tag = select(MovieTag).where(MovieTag.movie_id == movie.id)
            movie_tags = session.execute(stmt_movie_tag).scalars().all()

            # 通过关联表查找标签名称
            tags = []
            for mt in movie_tags:
                stmt_tag = select(Tag).where(Tag.id == mt.tag_id)
                tag = session.execute(stmt_tag).scalar_one()
                tags.append(tag)
            tag_names = [tag.name for tag in tags]

            # 构建 LangChain Document：将电影文本信息拼接为 page_content
            # 注意：ChromaDB metadata 只接受 str/int/float/bool，列表和 None 需转换
            document = Document(
                page_content=f"{movie.title} {movie.director} {movie.stars} {movie.description} {movie.summary} {' '.join(tag_names)}",
                metadata={
                    "id": movie.id,
                    "tags": ", ".join(tag_names) if tag_names else "",  # list → 逗号分隔字符串
                    "poster_local_path": movie.poster_local_path or "",  # None → 空字符串
                }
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
    """将文档向量化并存入 ChromaDB 向量数据库

    分为两个阶段：
    1. 文本向量化：将每个文档块的 page_content 编码为向量，存入 ChromaDB
    2. 海报向量化：将每部电影的海报图片编码为向量，作为额外的检索维度存入

    向量化使用 embedding_model（支持多模态，如 CLIP 模型可同时编码文本和图像）。
    """
    # 获取 ChromaDB 电影集合（如果不存在则自动创建）
    collection = get_movie_collection()

    texts = []
    metadatas = []
    ids = []
    embeddings = []

    # ---- 第一阶段：文本向量化 ----
    for i, doc in enumerate(documents):
        # 使用 embedding_model 将文本编码为向量
        text_emb = embedding_model.encode([doc.page_content])[0].tolist()
        embeddings.append(text_emb)
        texts.append(doc.page_content)
        metadatas.append(doc.metadata)
        # 每个 chunk 使用唯一 ID：movie_{电影ID}_chunk_{chunk序号}
        ids.append(f"movie_{doc.metadata['id']}_chunk_{i}")

    # ---- 第二阶段：海报向量化 ----
    # added_posters 集合用于去重，确保每部电影只添加一次海报向量
    added_posters = set()
    for doc in documents:
        movie_id = doc.metadata["id"]
        # 跳过已处理过的电影海报
        if movie_id in added_posters:
            continue
        added_posters.add(movie_id)

        local_path = doc.metadata.get("poster_local_path")
        # 检查海报文件是否存在
        if local_path and Path(local_path).exists():
            # 使用 PIL 加载图片，embedding_model 编码为向量
            image = Image.open(local_path)
            image_emb = embedding_model.encode([image])[0].tolist()
            embeddings.append(image_emb)
            texts.append("")  # 海报向量不关联文本内容
            metadatas.append({
                "id": movie_id,
                "type": "poster",           # 标记此向量为海报类型
                "poster_local_path": local_path,
            })
            ids.append(f"movie_{movie_id}_poster")

    # 批量写入 ChromaDB
    collection.add(
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids,
    )


def movie_to_chroma(force: bool = False) -> None:
    """主入口函数：将电影数据导入 ChromaDB 向量数据库

    完整流程：
    1. 检查 ChromaDB 是否已有数据，有则跳过（force=True 可强制重建）
    2. 从 SQLite 数据库读取所有电影信息（文本 + 标签）
    3. 对文本进行分割，生成语义块
    4. 将文本块和海报图片分别向量化，存入 ChromaDB

    Args:
        force: 是否强制重建，即使 ChromaDB 已有数据
    """
    logger.info("开始将电影数据导入到 ChromaDB")

    # 检查 ChromaDB 是否已有数据，避免重复导入
    if not force:
        collection = get_movie_collection()
        existing_count = collection.count()
        if existing_count > 0:
            logger.info(f"ChromaDB 已有 {existing_count} 条向量数据，跳过导入")
            return

    # 步骤1：从数据库获取电影信息，构建 Document 列表
    documents = get_movie_info()
    # 步骤2：文本分割，生成小粒度的语义块
    documents = split_documents(documents)
    # 步骤3：向量化并存入 ChromaDB
    add_documents_to_chroma(documents)

if __name__ == "__main__":
    movie_to_chroma()