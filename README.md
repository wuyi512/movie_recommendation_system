# 电影推荐系统 V2.0 README（Chroma轻量向量库版）
## 版本迭代说明
V1.0：单文本MiniLM、内存临时向量，重启丢失向量，检索慢、不支持图文。
V2.0 轻量化升级：
1. 全套**2B多模态轻量模型**（Embedding+Reranker均2B，8G显存流畅运行）
2. 向量库替换为 **Chroma本地文件向量库**，舍弃Milvus，不用Docker、不用启动独立服务，单文件持久化向量
3. 两阶段检索：Chroma粗召回 + Qwen3-VL-Reranker-2B多模态精排
4. 支持文搜电影、海报图搜电影、图文混合检索
5. 自动模型下载、权重校验、GPU/CPU自动兼容
6. 保留原有协同过滤，实现「多模态语义+用户评分」混合推荐

### V2.0 对比V1.0核心升级点
1. **AI模型轻量化（双2B）**
弃用MiniLM，通义千问多模态套件：
- Qwen3-VL-Embedding-2B：图文统一编码，输出2048维向量
- Qwen3-VL-Reranker-2B：多模态交叉重排，低显存友好
- 内置魔搭ModelScope自动断点下载，自动校验分片完整性
2. **向量存储轻量化（Chroma本地库）**
- 纯本地文件夹持久化向量，无需后台服务、无端口占用、不用Docker
- 950条电影数据存储占用极小，重启自动加载向量，不会丢失
- 极简API，封装好批量插入、相似度检索、增量更新
3. **推荐链路：两阶段混合推荐**
粗召回（Chroma余弦检索Top50）→ 多模态Reranker精排打分 → 协同过滤加权融合
4. **新增多模态能力**
文本检索、海报图片检索、图文联合检索
5. **工程极简优化**
- 零额外中间件依赖，仅Python即可完整运行推荐系统
- 前端新增图片上传、图文检索页面
- 一键脚本：模型校验、批量向量入库、海报同步

## 主要功能
### 继承V1.0基础功能
- 电影分页列表、电影详情展示
- 用户注册/登录、用户观影评分
- 基于用户评分的协同过滤推荐
- IMDB电影海报批量自动同步

### V2.0 新增功能
1. 多模态图文检索：文字搜电影、上传海报搜相似影片
2. 轻量两阶段精准推荐（Chroma召回+2B多模态Reranker精排）
3. 本地Chroma向量持久化，关闭程序向量不丢失
4. 全自动模型管理：缺失自动下载、权重损坏自动检测
5. 增量向量入库：新增电影无需重建全部向量

## 技术栈
### 前端
Vue 3 + Vite
Vue Router4、Axios、Bootstrap5、Element Plus（图片上传/预览）

### 后端核心
Python3.10+
Django6.0 + DRF
数值计算：NumPy、Pandas
向量数据库：**Chroma**（本地文件型，无服务）
多模态AI套件（全部2B）
- Qwen3-VL-Embedding-2B 图文向量化
- Qwen3-VL-Reranker-2B 多模态重排
模型下载：modelscope、huggingface_hub
图像处理：Pillow、transformers、qwen-vl-utils

### 业务数据库
SQLite（开发）/ MySQL（生产可选）

## 项目完整结构
```
.
├── movie-frontend/                # Vue3前端
│   ├── src/
│   │   ├── components/            # 海报上传、预览组件
│   │   ├── pages/
│   │   │   ├── SearchText.vue     # 文本检索页
│   │   │   ├── SearchImage.vue    # 图片海报检索页
│   │   │   ├── Recommend.vue       # 混合推荐结果页
│   │   ├── services/             # API请求封装
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── router.js
│   ├── package.json
│   └── vite.config.js
├── movie_recommendation_system/   # Django后端
│   ├── common/                    # 通用工具包（V2新增）
│   │   ├── Common.py              # 模型下载、权重校验、推理测试
│   │   ├── chroma_client.py       # Chroma向量库封装（替代Milvus）
│   │   └── multimodal_recommend.py # 两阶段推荐核心逻辑
│   ├── movie/                     # 电影业务应用
│   │   ├── migrations/
│   │   ├── models.py              # 电影、用户评分模型
│   │   ├── recommender.py         # 混合推荐融合（语义+协同过滤）
│   │   ├── vector_import.py       # 批量电影图文写入Chroma
│   │   ├── update_poster_urls.py  # IMDB海报同步脚本
│   │   ├── urls.py
│   │   └── views.py               # 多模态检索接口
│   ├── movie_recommendation_system/
│   │   ├── settings.py
│   │   ├── .env                   # 环境配置（模型路径、chroma存储路径）
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── manage.py
├── models/                        # 自动下载存放2B多模态模型
│   ├── Qwen3-VL-Embedding-2B/
│   └── Qwen3-VL-Reranker-2B/
├── chroma_db/                      # Chroma向量持久化文件夹（自动生成）
├── data/                           # 电影数据集、本地缓存海报图片
├── requirements.txt
├── .gitignore
└── README.md
```

## 环境安装部署
### 前置条件
1. Python >=3.10，推荐8G显存NVIDIA显卡；6G显存可开启4bit量化，可支持仅CPU运行
2. Node.js >=18（前端打包运行）
3. **无需Docker、无需额外数据库服务**

### 1. 克隆项目
```bash
git clone git@github.com:wuyi512/movie_recommendation_system.git
cd movie_recommendation_system
```

### 2. 后端虚拟环境 & 依赖安装
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```
安装全部依赖：
```bash
pip install -r requirements.txt
```
requirements.txt核心新增包：
```
torch>=2.4.0
transformers>=4.57.0
modelscope
huggingface_hub
chromadb>=0.5.0
pillow
qwen-vl-utils
numpy
pandas
djangorestframework
```

### 3. 前端依赖安装
```bash
cd movie-frontend
npm install
```

### 4. 环境配置 .env
路径：`movie_recommendation_system/.env`
```env
# Chroma向量库本地存储目录
CHROMA_PERSIST_PATH=../chroma_db
CHROMA_COLLECTION_NAME=movie_multimodal

# 模型根目录
MODELS_PATH=../models

# 可选第三方接口
OPENAI_API_KEY=
API_URL=
```

### 5. 初始化业务数据库
```bash
python manage.py migrate
# 可选创建后台管理员
python manage.py createsuperuser
```

### 6. 自动下载并校验2B多模态模型
运行通用工具脚本，自动检测模型缺失、自动从魔搭下载、自动测试推理可用性：
```bash
python common/Common.py
```
执行后输出向量维度、reranker打分，代表模型加载正常。

### 7. 批量生成电影图文向量存入Chroma
读取data数据集，自动生成图文向量持久化到本地chroma_db文件夹：
```bash
python movie/vector_import.py
```
仅950条电影，执行速度极快。

## 项目启动
### 1. 启动Django后端
```bash
python manage.py runserver
# 后端地址：http://127.0.0.1:8000
```

### 2. 启动前端开发服务
```bash
cd movie-frontend
npm run dev
# 前端访问：http://localhost:5173
```

## V2.0 推荐完整流程（Chroma版）
1. **粗召回（Chroma本地向量检索）**
用户输入文本 / 上传海报图片 → Qwen3-VL-Embedding-2B生成2048维向量 → Chroma本地库余弦相似度检索Top50候选电影
2. **精排（多模态Reranker）**
将用户查询与50条候选电影图文配对送入Qwen3-VL-Reranker-2B，输出相关性分数重新排序，过滤低匹配影片
3. **混合加权推荐**
精排语义分数 × 0.7 + 用户协同过滤匹配分数 × 0.3，输出最终个性化推荐列表

## 后端API接口清单
| 接口                    | 请求方式 | 功能                                    |
| ----------------------- | -------- | --------------------------------------- |
| `/api/movies/`          | GET      | 分页获取全部电影                        |
| `/api/recommend/text/`  | POST     | 文本描述检索电影                        |
| `/api/recommend/image/` | POST     | 上传海报图片检索相似电影                |
| `/api/recommend/mix/`   | POST     | 文字+海报图文联合检索                   |
| `/api/recommend/user/`  | GET      | 当前用户混合个性化推荐（语义+协同过滤） |
| `/api/user/login/`      | POST     | 用户登录                                |
| `/api/user/register/`   | POST     | 用户注册                                |

## 配套运维脚本
1. `common/Common.py`：模型自动下载、分片校验、推理测试
2. `common/chroma_client.py`：Chroma增删查改、向量检索、集合管理封装
3. `movie/vector_import.py`：批量/增量写入电影图文向量到Chroma
4. `movie/update_poster_urls.py`：拉取IMDb海报并缓存本地

## 数据集来源
IMDB Top 1000 Movies Dataset
海报素材来自IMDb公开图片接口，自动缓存至本地data文件夹

## 注意事项
1. **模型磁盘占用（双2B轻量化）**
Qwen3-VL-Embedding-2B ≈4GB；Qwen3-VL-Reranker-2B≈4GB
磁盘预留≥10GB空间即可。
2. **硬件适配**
- 推荐：8G显存显卡，双模型同时加载流畅
- 6G显存：开启4bit量化加载模型
- 无GPU：CPU运行，速度偏慢，仅用于测试
3. Chroma为本地文件存储，无需启动任何服务，程序运行自动读取`chroma_db`文件夹，关闭程序向量永久保存。
4. 禁止手动删除`chroma_db`文件夹，删除后向量全部丢失，需重新执行`vector_import.py`生成。
5. Qwen3-VL-Reranker-2B是多模态专用模型，**不能使用sentence_transformers.CrossEncoder加载**，项目内置专用推理封装。
6. 数据量仅950条，Chroma性能完全足够，查询毫秒级返回结果，无性能瓶颈。
7. 新增电影只需执行增量向量脚本，无需重建全部向量集合。

## V1.0 迁移升级指南
1. 安装新增依赖：`pip install chromadb torch transformers modelscope pillow qwen-vl-utils`
2. 删除旧MiniLM模型文件夹，新建`models`目录，运行`python common/Common.py`自动下载两套2B多模态模型
3. 无需安装/启动Milvus、Docker，直接使用本地chroma_db文件夹存储向量
4. 执行`python movie/vector_import.py`批量生成电影向量库
5. 前端执行`npm install`，新增图片检索页面
6. 原有登录、电影列表、协同过滤功能完全兼容
7. 内置降级逻辑：Chroma读取失败时自动切换V1.0内存向量简易推荐
