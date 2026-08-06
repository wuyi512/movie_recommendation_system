import sys
from pathlib import Path

import torch
from transformers import AutoProcessor, AutoModel

from common import *
from config import config_manager
from utils import check_model_dir, get_project_root


class RerankerModel:
    """
    Reranker 重排序模型封装，采用单例 + 懒加载模式。
    基于 Qwen3-VL-Reranker，对召回结果按相关性重新打分排序。

    类变量：
        _instance:    单例实例引用
        _model:       AutoModel 权重，只加载一次
        _processor:   AutoProcessor 多模态处理器
        _vl_reranker: Qwen3VLReranker 官方推理器
    """

    _instance = None
    _model = None
    _processor = None
    _vl_reranker = None

    def __new__(cls):
        """单例模式：首次调用创建实例，之后始终返回同一个实例。"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """
        懒加载初始化：仅在首次实例化时加载模型。
        依次加载 Processor → AutoModel → Qwen3VLReranker 推理器。
        """
        if self._model is not None:
            return
        self._model_name = config_manager.get(RERANKER_MODEL)
        self._model_path = get_project_root() / "models" / self._model_name # type: ignore
        # 校验模型文件完整性
        check_model_dir(str(self._model_path), self._model_name) # type: ignore

        # 加载多模态处理器（文本 + 图像）
        self._processor = AutoProcessor.from_pretrained(str(self._model_path))
        # 加载模型权重，bfloat16 半精度 + 自动设备分配，节省显存
        self._model = AutoModel.from_pretrained(
            str(self._model_path),
            torch_dtype=torch.bfloat16,
            device_map="auto",
            low_cpu_mem_usage=True,
        )
        self._model.eval()

        # 将模型目录加入 sys.path，以便导入官方推理脚本
        sys.path.insert(0, str(self._model_path))
        from scripts.qwen3_vl_reranker import Qwen3VLReranker

        self._vl_reranker = Qwen3VLReranker(model_name_or_path=str(self._model_path))

    def rerank(self, query: str, documents: list[str]) -> list[float]:
        """
        对文档列表按与 query 的相关性重新打分。

        Args:
            query:     用户查询文本
            documents: 待重排序的文档列表（Chroma 召回结果）

        Returns:
            list[float]: 每个文档的相关性分数，越高越相关
        """
        inputs = {
            "instruction": "Rank documents by relevance to query",
            "query": {"text": query},
            "documents": [{"text": doc} for doc in documents],
            "fps": 1,
        }
        scores = self._vl_reranker.process(inputs) # type: ignore
        # Tensor → Python float（兼容已为 float 的情况）
        return [s.item() if hasattr(s, 'item') else float(s) for s in scores]


# 模块级单例：全局统一入口，import 即可用
reranker_model = RerankerModel()