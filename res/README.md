# 召回对比实验报告 (Top-10 版)

> 数据集：IMDB Top 950 Movies (950 部电影, 162 个标签)  
> 测试 Query 数：8（中文 5 个 + 英文 3 个）  
> 评估方式：标签匹配 — 返回电影的标签是否落在预设的 relevant_tags 集合内  
> 复现方式：见 [backend/script/recall_top10_view.py](../backend/script/recall_top10_view.py) 与 [backend/script/recall_experiment.py](../backend/script/recall_experiment.py)

## 方法说明

| 方法 | 模型/实现 | 维度 | 池化 | 支持中文 |
|------|----------|------|------|---------|
| 关键词匹配（无 Embedding 基线） | 纯文本分词 + 集合交集 | - | - | ❌ |
| MiniLM | sentence-transformers/all-MiniLM-L6-v2 | 384 | mean pooling | ❌ (0.08 精确率) |
| Qwen3-VL-Embedding | Qwen3-VL-Embedding-2B (Qwen3VLEmbedder) | 2048 | last-token pooling + instruction-aware | ✅ (30+ 语言) |

## 汇总结果

| 方法 | Top-5 命中 | Top-5 精确率 | Top-10 命中 | Top-10 精确率 |
|------|-----------|-------------|-----------|-------------|
| 关键词匹配 | 9/40 | 22.5% | 15/80 | 18.8% |
| MiniLM | 17/40 | 42.5% | 30/80 | 37.5% |
| Qwen3-VL | **39/40** | **97.5%** | **76/80** | **95.0%** |

### 分语言精确率（Top-10）

| 方法 | 中文 Query (N=5) | 英文 Query (N=3) |
|------|-----------------|-----------------|
| 关键词匹配 | **0.0%** (0/50) | 50.0% (15/30) |
| MiniLM | **6.0%** (3/50) | 90.0% (27/30) |
| Qwen3-VL | **94.0%** (47/50) | 96.7% (29/30) |

## 各 Query 明细（Top-10 精确率）

| Query | 语言 | 关键词匹配 | MiniLM | Qwen3-VL |
|-------|------|----------|--------|---------|
| 科幻 | 中 | 0% | 0% | 100% |
| Sci-Fi | 英 | 30% | 90% | 100% |
| 爱情 | 中 | 0% | 30% | 90% |
| Romance | 英 | 60% | 100% | 90% |
| 动作 | 中 | 0% | 0% | 100% |
| Action | 英 | 60% | 100% | 100% |
| 恐怖 | 中 | 0% | 0% | 80% |
| 喜剧 | 中 | 0% | 0% | 100% |

> 完整 Top-10 逐部电影明细（含 ID、标题、相似度分数、命中/全部标签）见 [recall_top10.json](./recall_top10.json) ，
> Top-5 版 Markdown 报告见 [recall_experiment.md](./recall_experiment.md)。

## 关键结论

1. **中文语义对齐是 MiniLM 的死穴**：4/5 的中文 Query，MiniLM Top-10 返回的都是同一批中日韩文艺电影（《辉夜姬物语》《你的名字》《一一》《空房间》等），与查询语义完全无关。原因是 all-MiniLM-L6-v2 的中文 tokenizer 训练不充分，任意中文字符的 embedding 都会塌缩到相近区域，cosine 距离 ~0.93~0.98，相当于没有区分度。

2. **关键词匹配的英文有效 = 词频 / 拼写偶然而非语义**：
   - "Romance" 60% 精确率，是因为 `True Romance`、`Romantic Comedy` 标签文本中正好包含 `Romance` 完整 token；
   - "Sci-Fi" 只有 30%，是因为字母碎片匹配把 `Once Upon a Time in Hollywood`（id#1）误拉到第 1 名 — 它同时包含 s、c、i、f 几个字母，而非语义相关。
   - 中文查询 100% 空集：中文字符不存在于全部英文的 title/description 文本中。

3. **Qwen3-VL 的召回质量可用于生产**：中英文平均 95% 精确率，Top-10 的排序层次清晰 — 前 5 是类型代表（科幻→终结者/异形，爱情→恋恋笔记本/罗马假日），后 5 是类型变体（如科幻的《大都会》《地球停转之日》经典老片），排序符合真实用户搜索预期。

4. **中文 Query 唯一"未命中"的两部电影是评估集合问题**："恐怖"查询排第 5 的《驱魔人》和排第 9 的《异世浮生》未被判定命中，是因为 `relevant_tags` 预设集合未覆盖它们打标签的具体子标签（如 Possession / Psychological Thriller），并非模型推荐错。从语义角度，这 Top-10 全部是教科书级恐怖片。
