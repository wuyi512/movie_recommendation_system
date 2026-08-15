# 电影推荐系统 V2.0

## 项目简介

基于**三层混合召回**的电影推荐系统。后端使用 FastAPI + SQLAlchemy + ChromaDB，前端使用 React 19 + TypeScript，结合 Qwen3-VL 系列模型（Embedding + Reranker）实现中文关键词到英文标签的精准语义匹配与重排序。

相比 V1.0（Vue + Django + MiniLM 余弦相似度），V2.0 在召回准确性、中文语义理解和推荐可解释性上有质的提升。

### V1.0 → V2.0 架构升级

| 维度         | V1.0                     | V2.0                                                |
| ------------ | ------------------------ | --------------------------------------------------- |
| **前端**     | Vue.js 3 + JS            | React 19 + TypeScript                               |
| **后端**     | Django 6.0 + DRF         | FastAPI + Uvicorn                                   |
| **数据库**   | Django ORM (SQLite)      | SQLAlchemy + SQLite（手动管理）                     |
| **向量库**   | 无                       | ChromaDB                                            |
| **嵌入模型** | all-MiniLM-L6-v2 (384维) | Qwen3-VL-Embedding-2B                               |
| **排序模型** | 无（余弦相似度排序）     | Qwen3-VL-Reranker-2B                                |
| **召回策略** | 单一内容推荐             | 三层混合召回（Tag硬过滤 + 向量召回 + Reranker重排） |
| **中文支持** | 不支持                   | 中文关键词→英文标签词表映射                         |
| **海报**     | IMDb URL 存库            | Selenium 自动下载到本地                             |
| **环境管理** | venv + pip               | conda (environment.yaml)                            |
| **用户认证** | 登录/注册                | 无（聚焦推荐核心）                                  |

### 主要功能

- 电影列表浏览（分页，每页 12 部）
- 关键词搜索推荐（支持中文，如"科幻""动作""爱情"）
- 三层混合召回：Tag 硬过滤 → 向量召回 → Reranker 重排
- 电影详情弹窗（导演、主演、标签、剧情简介、影评摘要）
- 海报本地化展示（950 部电影海报已下载到本地）

## 技术栈

### 前端

- React 19 + TypeScript 4.9
- Create React App 5 (react-scripts)
- @testing-library/react (单元测试)

### 后端

- FastAPI 0.141 + Uvicorn（热重载）
- SQLAlchemy 2.0（ORM + 原生 SQL 混用）
- ChromaDB 1.5（向量存储与 ANN 检索）
- sentence-transformers 5.7（模型加载）
- Selenium（海报自动下载）

### AI 模型

- **Embedding**：Qwen3-VL-Embedding-2B（文本→向量）
- **Reranker**：Qwen3-VL-Reranker-2B（候选集→相关性打分）
- 模型文件位于 `models/` 目录下

### 数据库

- SQLite：电影元数据、标签、电影-标签关联
- ChromaDB：电影文本向量（1248 chunks）

## 项目结构

```
.
├── backend/                        # 后端项目
│   ├── common/                     # 公共常量与工具
│   ├── config/                     # 配置管理
│   │   ├── chat_model.py           # OpenAI 兼容 API 配置
│   │   ├── chroma.py               # ChromaDB 客户端
│   │   ├── embedding_model.py      # Embedding 模型单例
│   │   ├── reranker_model.py       # Reranker 模型单例
│   │   ├── sqlite.py               # SQLite 会话工厂
│   │   └── logger.py               # 日志配置
│   ├── schemas/                    # SQLAlchemy ORM 模型
│   │   ├── movie.py                # Movie 表
│   │   ├── tag.py                  # Tag 表
│   │   └── movie_tag.py            # MovieTag 关联表
│   ├── vo/                         # 视图对象（Pydantic）
│   │   ├── movies.py               # Movies VO（API 响应）
│   │   └── tags.py                 # Tags VO
│   ├── service/                    # 业务逻辑层
│   │   ├── get_movie.py            # 电影查询（分页/详情）
│   │   ├── hybrid_recall.py        # 混合召回（中文关键词→Tag硬过滤）
│   │   └── recommend.py            # 推荐核心（三层流水线）
│   ├── script/                     # 数据脚本
│   │   ├── import_csv_to_db.py     # CSV→SQLite 导入 + 海报下载
│   │   └── movie_to_chroma.py      # SQLite→ChromaDB 向量入库
│   ├── web/                        # Web 层
│   │   ├── web_app.py              # FastAPI 应用（CORS + 静态文件）
│   │   └── routers/                # 路由
│   │       ├── movies.py           # 电影列表/详情 API
│   │       └── recommend.py        # 推荐API
│   ├── utils/                     # 工具函数
│   ├── application.yml             # 配置文件（端口/模型/DB路径）
│   └── main.py                     # 启动入口
├── forentend/                      # 前端项目
│   ├── src/
│   │   ├── App.tsx                 # 主页面（列表 + 搜索 + 详情弹窗）
│   │   ├── App.css                 # 暗色主题样式
│   │   ├── api.ts                  # API 调用封装
│   │   ├── types.ts                # TypeScript 类型定义
│   │   └── index.tsx               # 入口文件
│   └── package.json
├── models/                         # AI 模型文件
│   ├── Qwen3-VL-Embedding-2B/
│   └── Qwen3-VL-Reranker-2B/
├── database/                       # 数据目录（运行时生成）
│   ├── movie_recommendation.db      # SQLite 数据库
│   └── posters/                    # 本地海报图片
├── chroma_db/                      # ChromaDB 向量库（运行时生成）
├── environment.yaml                # Conda 环境文件
└── README.md                       # 本文件（V2.0）
```

## 安装步骤

### 1. 克隆仓库

```bash
git clone git@github.com:wuyi512/movie_recommendation_system.git
cd movie_recommendation_system
```

### 2. 创建 Conda 环境

```bash
# 从 environment.yaml 创建环境（已包含所有后端依赖）
conda env create -f environment.yaml

# 激活环境
conda activate movie-rec
```

> 环境名称为 `movie-rec`，Python 3.11，已包含 FastAPI、ChromaDB、sentence-transformers、Selenium 等全部后端依赖。

### 3. 下载 AI 模型

项目使用 Qwen3-VL 系列模型，需将模型文件放在 `models/` 目录下：

```
models/
├── Qwen3-VL-Embedding-2B/    # 文本嵌入模型
└── Qwen3-VL-Reranker-2B/     # 重排序模型
```

模型来源：

- [Qwen3-VL-Embedding-2B](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B)
- [Qwen3-VL-Reranker-2B](https://huggingface.co/Qwen/Qwen3-VL-Reranker-2B)

### 4. 安装前端依赖

```bash
cd forentend
npm install
cd ..
```

### 5. 配置文件

后端配置位于 [backend/application.yml](backend/application.yml)：

```yaml
server:
  port: 8080
  host: 0.0.0.0

ai:
  rerank:
    model: Qwen3-VL-Reranker-2B
  embedding:
    model: Qwen3-VL-Embedding-2B

db:
  sqlite:
    path: movie_recommendation.db
  chroma:
    path: chroma_db
    collection: movie_collection
```

### 6. 初始化数据

首次运行时，启动后端会自动执行数据导入：

```bash
cd backend
python main.py
```

启动流程：

1. 从 CSV 导入 950 部电影到 SQLite（含标签切割、海报下载）
2. 将电影文本编码后写入 ChromaDB（1248 chunks）
3. 加载 AI 模型
4. 启动 FastAPI 服务（端口 8080，热重载）

> 首次运行耗时较长（海报下载 + 向量编码），后续启动会跳过已导入的数据。

## 使用方法

### 1. 启动后端

```bash
cd backend
python main.py
```

后端服务运行在 `http://localhost:8080`

### 2. 启动前端

```bash
cd forentend
npm start
```

前端服务运行在 `http://localhost:3000`

### 3. 访问系统

浏览器打开 `http://localhost:3000`，即可使用电影推荐系统。

## 核心功能说明

### 三层混合召回推荐

推荐系统采用三层流水线架构，兼顾精确性与召回率：

```mermaid
flowchart TD
    A[用户输入<br/>如：科幻] --> B[Step 1: 中文关键词解析<br/>词表子串匹配<br/>↓<br/>强标签 Sci-Fi<br/>权重 ≥ 0.8]

    B --> C[Step 2a: Tag 硬过滤<br/>SQL 精确匹配标签<br/>召回约 20 部]
    B --> D[Step 2b: 向量召回<br/>ChromaDB ANN 检索<br/>召回约 20 部]

    C --> E[Step 3: 合并去重<br/>tag_hits + vector_hits<br/>tag 命中优先排前]
    D --> E

    E --> F[Step 4: Reranker 重排序<br/>Qwen3-VL-Reranker-2B 打分<br/>按相关性降序取 Top-N]
```

**设计思路：**

- **Step 2a（Tag 硬过滤）** 保证「不要错」——SQL 精确匹配标签，100% 语义命中
- **Step 2b（向量召回）** 保证「不要漏」——embedding 语义近邻，覆盖 tag 未覆盖的冷门片
- **Step 4（Reranker）** 保证「顺序对」——对全部候选项重新打分，把最相关的排到最前

### 中文关键词映射

[hybrid_recall.py](backend/service/hybrid_recall.py) 内置约 170 条中文→英文标签映射词表：

```python
(["科幻", "未来科技", "赛博朋克", "机器人", "太空"], "Sci-Fi", 1.0),
(["太空歌剧", "星际", "银河帝国"], "Space Sci-Fi", 1.0),
(["人工智能", "AI", "机器人觉醒"], "Artificial Intelligence", 1.0),
# ... 约 170 条
```

用户输入中文关键词后，通过子串匹配映射到英文标签，再对权重 ≥ 0.8 的强标签做 SQL 硬过滤。

### 标签切割策略

CSV 数据中标签字段按 `逗号+空格`（`", "`）分割，单个标签内部的逗号替换为连字符 `-`：

```python
# "Sci-Fi, Coming-of-Age, Hand-Drawn Animation"
# → ["Sci-Fi", "Coming-of-Age", "Hand-Drawn Animation"]
```

这避免了 "Sci-Fi" 被错误切割为 "Sci" 和 "Fi" 的问题。

### 海报下载

使用 Selenium 无头浏览器从 IMDb 自动下载海报到 `database/posters/` 目录：

- 反检测策略（自定义 User-Agent、禁用自动化标志）
- 超时重试 + 浏览器重启
- 文件名格式：`{编号}_{电影标题}.jpg`

### API 接口

| 方法 | 路径                                              | 说明                           |
| ---- | ------------------------------------------------- | ------------------------------ |
| GET  | `/api/movies/list?page=1&page_size=12`            | 电影列表分页                   |
| GET  | `/api/movies/{movie_id}`                          | 电影详情（含标签、简介、影评） |
| GET  | `/api/recommend/keywords?query=科幻&n_results=10` | 关键词推荐                     |
| GET  | `/posters/{filename}`                             | 海报图片静态资源               |

### 响应数据结构

```json
{
  "id": 939,
  "title": "Dune: Part Two",
  "director": "Denis Villeneuve",
  "actor": "Timothée Chalamet, Zendaya, Rebecca Ferguson",
  "img_path": "posters/0939_Dune Part Two.jpg",
  "tags": [
    { "id": 4, "name": "Drama" },
    { "id": 22, "name": "Sci-Fi" },
    { "id": 23, "name": "Sci-Fi Epic" }
  ],
  "description": "As Hollywood's Golden Age is winding down...",
  "summary": "Lauded for its intense action and impressive stunts..."
}
```

## 召回对比消融实验

为了量化验证「三层混合召回」尤其是 Embedding 选型的效果，在 **V2.0 代码库上做了一组最小化离线对比实验**：
在不启动 FastAPI / 前端的前提下，直接连接 `database/movie_recommendation.db` (SQLite)，
对 8 个 Query（中文 5 + 英文 3）分别跑 **三种召回方法** 的 Top-10，以「返回电影标签是否落在预设 relevant_tags 集合内」为评估指标。

> 实验脚本：[recall_top10_view.py](backend/script/recall_top10_view.py) / [recall_experiment.py](backend/script/recall_experiment.py)  
> 原始数据与详细报告：[res/README.md](res/README.md) / [res/recall_top10.md](res/recall_top10.md) / [res/recall_top10.json](res/recall_top10.json) / [res/recall_experiment.md](res/recall_experiment.md)

### 三种对比方法

| 方法 | 模型/实现 | 维度 | 池化方式 | 说明 |
|------|----------|------|---------|------|
| 关键词匹配（无 Embedding 基线） | 纯文本分词 + 集合交集 | - | - | 模拟"不用 ML"的传统检索做法 |
| MiniLM | all-MiniLM-L6-v2 (ModelScope) | 384 | mean pooling | 对应 V1.0 模型；英文为主，中文基本失效 |
| **Qwen3-VL**（V2.0 线上模型） | Qwen3-VL-Embedding-2B + `Qwen3VLEmbedder` | 2048 | last-token pooling + instruction-aware | 多语言 30+，指令感知，与线上向量库模型一致 |

> **⚠️ 实验发现的项目内模型 bug**：项目 ChromaDB 里入库的 Qwen3-VL 向量是用 `SentenceTransformer(..., mean pooling)` 编码的，而模型设计要求 last-token pooling + instruction。
> 这导致所有查询向量几乎塌缩（cosine 0.93~0.98），线上向量召回层实际被"Tag 硬过滤"层补偿。离线实验脚本使用官方 `Qwen3VLEmbedder` 修正了该问题，才得到 95% 精确率。
> 若线上想让向量召回真正生效，需用同样代码重建 ChromaDB。

### 汇总结果

| 方法 | Top-5 命中 | Top-5 精确率 | Top-10 命中 | Top-10 精确率 |
|------|-----------|-------------|-----------|-------------|
| 关键词匹配（无 Embedding） | 9/40 | 22.5% | 15/80 | 18.8% |
| MiniLM (V1.0) | 17/40 | 42.5% | 30/80 | 37.5% |
| **Qwen3-VL (V2.0)** | **39/40** | **97.5%** | **76/80** | **95.0%** |

### 分语言精确率（Top-10）

| 方法 | 中文 Query (N=5, 50 slots) | 英文 Query (N=3, 30 slots) |
|------|---------------------------|---------------------------|
| 关键词匹配 | **0.0%** | 50.0% |
| MiniLM | **6.0%** | 90.0% |
| **Qwen3-VL** | **94.0%** | 96.7% |

### 各 Query 精确率一览（Top-10）

| Query | 语言 | 关键词匹配 | MiniLM | Qwen3-VL |
|-------|------|----------|--------|---------|
| 科幻 | 中 | 0% | 0% | **100%** |
| Sci-Fi | 英 | 30% | 90% | **100%** |
| 爱情 | 中 | 0% | 30% | **90%** |
| Romance | 英 | 60% | 100% | 90% |
| 动作 | 中 | 0% | 0% | **100%** |
| Action | 英 | 60% | 100% | **100%** |
| 恐怖 | 中 | 0% | 0% | **80%** |
| 喜剧 | 中 | 0% | 0% | **100%** |

### 关键结论

1. **中文是必升级的分水岭**：所有中文 Query，纯关键词匹配 0%，MiniLM 只有 6%（并且每次返回同一批中日韩文艺片，因为中文字符 embedding 塌缩到了同一区域）；只有 Qwen3-VL 能稳定 94%。这是 V1.0→V2.0 换模型最硬核的量化理由。
2. **英文上 MiniLM 也能 90%，但排序不如 Qwen3-VL 稳定**：MiniLM 在 Sci-Fi Top-10 混进了传记片《The Right Stuff》（#7 非科幻），在 Romance 上全部中但排序偏欧式小众艺术片；Qwen3-VL 排序更符合大众预期（科幻前 5 是终结者/异形/第九区，爱情前 5 是罗马假日/爱在黎明/恋恋笔记本）。
3. **"无 Embedding 关键词匹配"完全不适合中文跨语料场景**：中文字符不可能出现在全英文 title/description 中，直接返回空。项目中 V2.0 的"Tag 硬过滤"不是做文本分词匹配，而是先通过 `_ZH_KEYWORDS` 人工词表把"科幻"翻译成 `Sci-Fi` 等英文标签再做 SQL 查标签表，因此线上有效。
4. **唯一未 100% 命中的 2 部是评估标签问题**：Qwen3-VL 在"恐怖"查询返回的《驱魔人》和《异世浮生》，在数据库的标签是 Psychological Thriller / Supernatural 等未被我们的 `relevant_tags` 枚举收录，并非模型推荐错。从语义角度两部都是教科书级恐怖片。

### 复现步骤

```bash
# 进入项目根目录，激活环境
conda activate movie-rec
# Top-10 版（含三部方法的逐部电影明细，运行一次后 embedding 被缓存）
python backend/script/recall_top10_view.py
# Top-5 版 + 生成 Markdown / JSON 报告
python backend/script/recall_experiment.py
# 结果输出到 res/ 目录
```

## 注意事项

- 确保 `models/` 目录下有完整的 Qwen3-VL 模型文件，否则推荐系统无法启动
- 首次运行需联网（下载海报 + 可能下载模型权重）
- ChromaDB 向量库位于 `chroma_db/`，删除后重启会自动重建
- SQLite 数据库位于 `database/movie_recommendation.db`
- 前端默认连接 `http://localhost:8080`，后端 CORS 已允许 `localhost:3000`
- 后端日志级别可在 `application.yml` 中调整（DEBUG/INFO/WARNING/ERROR）

## 数据集来源

- [IMDB Top 950 Movies Dataset (2025)](https://www.kaggle.com/datasets/vedikagupta0/imdb-top-950-movies-dataset-2025)

## 环境依赖

完整依赖见 [environment.yaml](environment.yaml)，核心依赖：

| 包                    | 版本         | 用途         |
| --------------------- | ------------ | ------------ |
| fastapi               | 0.141.1      | Web 框架     |
| uvicorn               | 0.52.1       | ASGI 服务器  |
| sqlalchemy            | 2.0.51       | ORM          |
| chromadb              | 1.5.9        | 向量数据库   |
| sentence-transformers | 5.7.0        | 模型加载     |
| torch                 | 2.13.0+cu132 | 深度学习后端 |
| transformers          | 5.14.1       | 模型推理     |
| selenium              | —            | 海报下载     |
| pydantic              | 2.13.4       | 数据校验     |
| python                | 3.11.15      | 运行时       |
