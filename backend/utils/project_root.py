# =============================================================================
# 项目根目录定位工具
# 功能：通过标记文件定位项目根目录、获取后端路径、自动配置 sys.path
# =============================================================================

from functools import lru_cache    # 缓存函数结果，避免重复计算
from pathlib import Path            # 面向对象的文件路径操作
import sys


@lru_cache(maxsize=1)
def get_project_root(
    start: Path | None = None,
    marker: tuple[str, ...] = (".git", ".gitignore")
) -> Path:
    """
    获取项目根目录。

    通过向上遍历目录树，查找包含标记文件（如 .git、.gitignore）的目录
    来确定项目根目录。使用 lru_cache 缓存结果，避免重复计算。

    Args:
        start (Path | None, optional): 起始目录。默认值为 None（使用当前文件所在目录）。
        marker (tuple[str, ...], optional): 查找的标记文件。默认值为 (".git", ".gitignore").

    Returns:
        Path: 项目根目录路径。
    """
    # 如果 start 为 None，则使用当前文件所在目录作为起始目录
    if start is None:
        start = Path(__file__).resolve()
    elif not isinstance(start, Path):
        start = Path(start).resolve()

    # 从起始目录开始，向上遍历所有父目录
    # start.parents 包含 start 本身及其所有祖先目录（从近到远）
    for parent in start.parents:
        # 检查当前目录是否包含任意一个标记文件
        if any((parent / marker).exists() for marker in marker):
            return parent

    # 兜底：如果遍历到根目录仍未找到标记文件，返回起始目录的父目录
    return start.parent


@lru_cache(maxsize=1)
def get_backend_path() -> Path:
    """
    获取后端目录路径。

    在项目根目录下查找 "backend" 子目录，如果不存在则抛出异常。

    Returns:
        Path: 后端目录路径。

    Raises:
        FileNotFoundError: 当后端目录不存在时抛出。
    """
    path = get_project_root() / "backend"
    if not path.exists():
        raise FileNotFoundError(f"后端目录 {path} 不存在")
    return path


def add_backend_path_to_sys_path():
    """
    将后端目录路径添加到 sys.path 中。

    确保后端模块可以被 Python 解释器正确导入，通常在脚本入口处调用。
    通过插入到 sys.path 头部（index=0），确保后端模块优先被搜索。
    """
    path = get_backend_path()
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


if __name__ == "__main__":
    # 测试：打印项目根目录和后端目录路径
    print(get_project_root())
    print(get_backend_path())
    add_backend_path_to_sys_path()
    print(sys.path)