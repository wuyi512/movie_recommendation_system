from sentence_transformers import SentenceTransformer

from common import *
from config import config_manager
from utils import check_model_dir, get_project_root


class EmbeddingModel:
    """
    Embedding 模型封装，采用单例 + 懒加载模式。
    全局只有一个实例，首次调用 encode() 时才加载模型权重。

    类变量：
        _instance: 单例实例引用
        _model:    SentenceTransformer 模型对象，只加载一次
    """

    _instance = None
    _model = None

    def __new__(cls):
        """单例模式：首次调用创建实例，之后始终返回同一个实例。"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """
        懒加载初始化：仅在首次实例化时加载模型。
        _model 已存在则直接跳过，避免重复加载 2B 权重。
        """
        if self._model is not None:
            return
        self._model_name = config_manager.get(EMBEDDING_MODEL)
        self._model_path = get_project_root() / "models" / self._model_name # type: ignore
        # 校验模型文件完整性
        check_model_dir(str(self._model_path), self._model_name) # type: ignore
        # 加载 SentenceTransformer 模型到 GPU/CPU
        self._model = SentenceTransformer(str(self._model_path), device=DEVICE)

    def encode(self, *args, **kwargs):
        """
        文本 / 图片 → 向量。

        用法：
            embedding_model.encode(["文本1", "文本2"])          # 批量文本
            embedding_model.encode([image])                    # 图片（Qwen3-VL 支持）
            embedding_model.encode(["文本"], normalize_embeddings=True)
        """
        return self._model.encode(*args, **kwargs) # type: ignore

    @property
    def model(self):
        """获取底层 SentenceTransformer 模型实例。"""
        return self._model


# 模块级单例：全局统一入口，import 即可用
embedding_model = EmbeddingModel()