# =============================================================================
# 模型文件检查与自动下载工具
# 功能：检查本地模型文件是否完整，缺失时自动从 HuggingFace / ModelScope 下载
# =============================================================================

import os
from pathlib import Path
# HuggingFace Hub：从 HuggingFace 下载模型
import huggingface_hub
# ModelScope：国内镜像源，HuggingFace 不可用时作为备选下载渠道
import modelscope


def check_model_dir(model_path: str, model_name: str):
    """检查模型目录完整性，缺失文件时自动下载

    参数:
        model_path: 模型本地存储路径
        model_name: 模型名称（如 Qwen/Qwen2-VL-7B-Instruct），用于拼接下载地址

    工作流程:
        1. 检查模型目录是否存在，不存在则创建
        2. 检查关键模型文件是否完整（config.json、tokenizer 配置、权重文件）
        3. 如有缺失，优先从 HuggingFace 下载，失败则回退到 ModelScope（国内镜像）
    """
    _model_path = Path(model_path)

    # ---- 第一步：确保模型目录存在 ----
    try:
        if not _model_path.exists() or not _model_path.is_dir():
            raise FileNotFoundError(f"Embedding 模型目录不存在: {_model_path}")
    except FileNotFoundError:
        # 目录不存在时自动创建
        os.makedirs(_model_path, exist_ok=True)

    # ---- 第二步：检查关键模型文件是否完整 ----
    try:
        # 必须存在的配置文件列表
        for f in [ "config.json", "tokenizer_config.json", "vocab.json",]:
            if not (_model_path / f).exists():
                raise FileNotFoundError(f"{model_name} 模型文件缺失: {f}")
        # 模型权重文件（safetensors 格式）
        index_file = _model_path / "model.safetensors"
        if not index_file.exists():
            raise FileNotFoundError(f"{model_name} 模型权重文件缺失: {index_file}")

    # ---- 第三步：文件缺失时自动下载 ----
    except FileNotFoundError as e:
        try:
            # 优先从 HuggingFace 下载（国际源，速度可能较慢）
            model_dir = huggingface_hub.snapshot_download(
                repo_id=f'Qwen/{model_name}',
                local_dir=str(model_path),
            )
        except Exception:
            # HuggingFace 不可用时，回退到 ModelScope 下载（国内镜像，速度更快）
            model_dir = modelscope.snapshot_download(
                f'Qwen/{model_name}',
                local_dir=str(model_path),
            )