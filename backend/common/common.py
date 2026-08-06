import torch


# ============================
# server 配置
# ============================
SERVER_PORT = "server.port"  # 服务端口
SERVER_HOST = "server.host"  # 监听所有网络接口
SERVER_LOGGER_FILE = "server.logger.file"  # 日志输出文件
SERVER_LOGGER_LEVEL = "server.logger.level"  # 日志级别

# ============================
# AI OpenAI 配置
# ============================
AI_OPENAI_MODEL = "ai.openai.model"  # 模型名称
AI_OPENAI_API_KEY = "ai.openai.api-key"  # API Key
AI_OPENAI_BASE_URL = "ai.openai.base-url"  # Base URL
AI_OPENAI_TEMPERATURE = "ai.openai.temperature"  # Temperature 参数
AI_OPENAI_TIMEOUT = "ai.openai.timeout"  # 请求超时时间

# Embedding 模型
EMBEDDING_MODEL = "ai.embedding.model"

# Rerank 模型
RERANKER_MODEL = "ai.rerank.model"

# 设备
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'

# Sqlite 数据库
DB_PATH = "db.sqlite.path"

# Chroma 数据库
CHROMA_DB_PATH = "db.chroma.path"
CHROMA_COLLECTION_NAME = "db.chroma.collection"
