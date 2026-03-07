# 电影推荐系统

## 项目简介

这是一个基于内容和协同过滤的电影推荐系统，使用Vue.js作为前端框架，Django作为后端框架，结合MiniLM模型实现智能电影推荐。

### 主要功能
- 电影列表浏览（支持分页）
- 基于内容的电影推荐
- 混合推荐（结合内容和协同过滤）
- 电影海报自动更新
- 用户登录/注册功能

## 技术栈

### 前端
- Vue.js 3
- Vue Router
- Axios
- Bootstrap 5

### 后端
- Django 6.0
- Django REST Framework
- Sentence-Transformers (MiniLM模型)
- NumPy
- Pandas

## 项目结构

```
.
├── movie-frontend/        # 前端项目
│   ├── src/               # 前端源代码
│   │   ├── components/    # Vue组件
│   │   ├── pages/         # 页面组件
│   │   ├── services/      # API服务
│   │   ├── App.vue        # 根组件
│   │   ├── main.js        # 入口文件
│   │   └── router.js      # 路由配置
│   ├── package.json       # 前端依赖
│   └── vite.config.js     # Vite配置
├── movie_recommendation_system/  # 后端项目
│   ├── movie/             # 电影应用
│   │   ├── migrations/    # 数据库迁移
│   │   ├── templates/     # 模板文件
│   │   ├── __init__.py
│   │   ├── admin.py       # 后台管理
│   │   ├── models.py      # 数据模型
│   │   ├── recommender.py # 推荐系统核心
│   │   ├── urls.py        # 路由配置
│   │   └── views.py       # 视图函数
│   ├── movie_recommendation_system/  # 项目配置
│   │   ├── __init__.py
│   │   ├── settings.py    # 项目设置
│   │   ├── urls.py        # 根路由
│   │   └── wsgi.py        # WSGI配置
│   └── manage.py          # 管理脚本
├── all-MiniLM-L6-v2/      # MiniLM模型
├── .gitignore             # Git忽略文件
└── README.md              # 项目说明
```

## 安装步骤

### 1. 克隆仓库

```bash
git clone git@github.com:wuyi512/movie_recommendation_system.git
cd movie_recommendation_system
```

### 2. 安装后端依赖

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境（Windows）
venv\Scripts\activate

# 激活虚拟环境（Linux/Mac）
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 安装前端依赖

```bash
cd movie-frontend
npm install
```

### 4. 配置数据库

在 `movie_recommendation_system/settings.py` 中配置数据库连接，默认使用SQLite。

### 5. 初始化数据库

```bash
# 回到项目根目录
cd ..

# 执行数据库迁移
python manage.py migrate

# 创建超级用户（可选）
python manage.py createsuperuser
```

### 6. 下载MiniLM模型

项目使用本地MiniLM模型，确保 `all-MiniLM-L6-v2` 目录存在。如果不存在，可以通过以下方式下载：

#### 方法1：使用Python代码下载

```bash
# 安装sentence-transformers
pip install sentence-transformers

# 下载模型（在Python中执行）
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
# 模型会自动下载到默认目录，需要将其复制到项目根目录并重命名为all-MiniLM-L6-v2
```

#### 方法2：直接从Hugging Face下载

1. 访问 [https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
2. 点击 "Download" 按钮下载模型文件
3. 将下载的文件解压到项目根目录，并重命名为 `all-MiniLM-L6-v2`

#### 方法3：使用Git LFS（推荐）

如果使用Git LFS，可以直接从仓库克隆模型：

```bash
# 安装Git LFS
git lfs install

# 克隆模型仓库
git clone https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
# 将克隆的目录重命名为all-MiniLM-L6-v2并移动到项目根目录
```

## 使用方法

### 1. 启动后端服务器

```bash
python manage.py runserver
```

后端服务将运行在 `http://127.0.0.1:8000/`

### 2. 启动前端开发服务器

```bash
cd movie-frontend
npm run dev
```

前端服务将运行在 `http://localhost:8080/`（或其他可用端口）

### 3. 访问系统

在浏览器中打开前端服务地址，即可访问电影推荐系统。

## 核心功能说明

### 推荐系统

- **基于内容的推荐**：使用MiniLM模型将电影标题和描述转换为向量，计算余弦相似度
- **协同过滤推荐**：基于用户评分历史，推荐相似用户喜欢的电影
- **混合推荐**：结合内容推荐和协同过滤推荐，提高推荐质量

### 电影海报更新

运行 `update_poster_urls.py` 脚本，自动从IMDb获取电影海报URL：

```bash
python update_poster_urls.py
```

### API接口

- `GET /api/movies/`：获取电影列表（支持分页）
- `GET /api/recommendations/`：获取推荐电影
- `GET /api/current-user/`：获取当前用户信息
- `POST /api/login/`：用户登录
- `POST /api/register/`：用户注册

## 注意事项

- 确保 `all-MiniLM-L6-v2` 模型目录存在，否则推荐系统将无法正常工作
- 首次运行时，推荐系统会构建内容矩阵，可能需要一些时间
- 电影海报更新脚本需要网络连接，以便从IMDb获取海报URL

## 数据集来源

本项目使用的电影数据集来自：
- [IMDB Top 950 Movies Dataset (2025)](https://www.kaggle.com/datasets/vedikagupta0/imdb-top-950-movies-dataset-2025)
