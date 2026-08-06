# =============================================================================
# YAML 配置文件加载工具
# 功能：安全加载 YAML 文件，支持默认值回退和必需键校验
# =============================================================================

from pathlib import Path
from typing import Any, Optional

import yaml


def yaml_loader(
    file_path: str | Path,
    default: Optional[dict[str, Any]] = None,
    required_keys: Optional[list] = None
) -> dict[str, Any]:
    """
    加载 YAML 文件并返回其内容。

    支持以下特性：
    - 文件不存在但有默认值时，返回默认值
    - 文件不存在且无默认值时，抛出 FileNotFoundError
    - 使用 yaml.safe_load 安全加载，防止任意代码执行
    - 支持点号分隔的嵌套键路径校验（如 "server.host"）

    Args:
        file_path (str | Path): YAML 文件路径。
        default (Optional[dict[str, Any]], optional): 文件不存在时使用的默认值。
        required_keys (Optional[list], optional): 必需的键路径列表，支持点号分隔的嵌套键。

    Returns:
        dict[str, Any]: YAML 文件解析后的字典内容。

    Raises:
        FileNotFoundError: 文件不存在且未提供默认值时抛出。
        ValueError: YAML 语法错误或必需的键缺失时抛出。
    """
    path = Path(file_path)
    # 从默认值开始，如果文件存在则会被覆盖
    data = default.copy() if default else {}

    # ---- 加载 YAML 文件 ----
    if path.exists():
        try:
            with path.open("r", encoding='utf-8') as f:
                # safe_load：安全加载，不会执行 YAML 中的任意 Python 代码
                data = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ValueError(f"YAML 语法错误 ({path}):  {e}")
    elif default is not None:
        # 文件不存在但有默认值：抛出异常，由调用方决定如何处理
        raise FileNotFoundError(f"YAML 文件 {path} 不存在")

    # ---- 校验必需的键是否存在（支持嵌套键路径） ----
    if required_keys:
        missing = []
        for key_path in required_keys:
            # 按点号拆分嵌套键路径，如 "database.host" -> ["database", "host"]
            keys = key_path.split(".")
            current = data
            # 逐层深入字典，检查每一层键是否存在
            for key in keys:
                if isinstance(current, dict) and key in current:
                    current = current[key]
                else:
                    # 任意一层找不到则标记为缺失，跳出当前键路径的检查
                    missing.append(key_path)
                    break
        if missing:
            raise ValueError(f"必需的键缺失: {', '.join(missing)}")
    return data