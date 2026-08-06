import os
from dotenv import load_dotenv

from utils import yaml_loader, get_backend_path
from common import *

# 加载 .env 文件中的环境变量
load_dotenv()

# 项目后端根目录
BACKEND_PATH = get_backend_path()
# 配置文件路径：backend/application.yml
CONFIG_FILE = BACKEND_PATH / "application.yml"


class ConfigManager:
    """
    配置管理器，负责加载和管理应用配置。
    采用单例模式，全局共享同一个配置实例。

    类变量：
        _config:   YAML 解析后的配置字典，全局只加载一次
        _instance: 单例实例引用
    """

    _config = None
    _instance = None

    def __new__(cls):
        """
        单例模式：首次调用时创建实例，之后始终返回同一个实例。
        确保整个应用生命周期内只有一个 ConfigManager 对象。
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_config(self, file=CONFIG_FILE, default=None, required_keys=None):
        """
        加载 YAML 配置文件，全局只加载一次。

        Args:
            file:          配置文件路径，默认 backend/application.yml
            default:       默认配置字典，当文件不存在时使用
            required_keys: 必须存在的配置键列表，用于校验配置完整性

        Returns:
            dict: 解析后的配置字典
        """
        if self._config is None:
            self._config = yaml_loader(
                file_path=file,
                default=default,
                required_keys=required_keys
            )
        return self._config

    def get(self, key_path: str, default=None):
        """
        通过点分路径获取配置值，支持占位符 ${ENV_VAR} 替换为环境变量。

        例如 application.yml 中：
            ai.openai.api-key: ${OPENAI_API_KEY}
        调用 config_manager.get("ai.openai.api-key") 会从系统环境变量中读取 OPENAI_API_KEY。

        Args:
            key_path: 配置键路径，用 "." 分隔层级，如 "server.port"、"ai.openai.model"
            default:  当键不存在或值为空时的默认返回值

        Returns:
            Any: 配置值；键不存在时返回 default
        """
        if self._config is None:
            raise RuntimeError("配置未加载，请先调用 load_config()")

        keys = key_path.split(".")
        current = self._config

        try:
            for key in keys:
                current = current[key]

            if isinstance(current, str) and current.startswith("${") and current.endswith("}"):
                current = os.getenv(current[2:-1], default)
            return current
        except (KeyError, TypeError):
            return default


# 模块级单例：import 即自动加载配置
config_manager = ConfigManager()
config_manager.load_config()

# 直接运行本文件时，打印服务端口号用于测试
if __name__ == "__main__":
    print(config_manager.get(SERVER_PORT))