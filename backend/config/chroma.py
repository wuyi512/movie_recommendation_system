import chromadb
from chromadb.config import Settings
from chromadb.api import ClientAPI

from common import *
from config import config_manager
from utils import get_project_root

DB_PATH = get_project_root() / "database"
CHROMA_PATH = DB_PATH / (config_manager.get(CHROMA_DB_PATH)) # type: ignore

# 创建本地持久化客户端
def get_chroma_client() -> ClientAPI:
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH),
    )
    return client

# 获取集合（自动创建不存在的集合）
def get_movie_collection():
    client = get_chroma_client()
    collection_name = config_manager.get(CHROMA_COLLECTION_NAME) # type: ignore
    coll = client.get_or_create_collection(
        name=collection_name,  # type: ignore
        metadata={"hnsw:space": "cosine"}
    )
    return coll