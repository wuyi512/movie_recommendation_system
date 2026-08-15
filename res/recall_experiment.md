# 召回对比实验报告

## 实验设计

- 数据集: IMDB Top 950 Movies (950 部电影, 162 个标签)
- 测试 Query 数: 8（中文 5 + 英文 3）
- 每方法取 Top-5
- 总可能命中数: 40
- 评估方式: 检查返回电影的标签是否与查询类型相关

## 方法说明

| 方法 | 模型 | 维度 | 池化方式 | 说明 |
|------|------|------|---------|------|
| 关键词匹配 | 无 | - | - | 简单文本分词匹配，无 ML |
| MiniLM | all-MiniLM-L6-v2 | 384 | mean pooling | 英文为主，不支持中文 |
| Qwen3-VL | Qwen3-VL-Embedding-2B | 2048 | last-token pooling | 多语言(30+)，Instruction-aware |

## 汇总结果

| 方法 | 总命中数 | 平均准确率 |
|------|---------|-----------|
| 关键词匹配 | 9/40 | 22.5% |
| MiniLM (all-MiniLM-L6-v2) | 17/40 | 42.5% |
| Qwen3-VL (Qwen3-VL-Embedding-2B) | 39/40 | 97.5% |

### 中文/英文 Query 分别统计

| 方法 | 中文准确率 | 英文准确率 |
|------|----------|----------|
| 关键词匹配 | 0.0% | 60.0% |
| MiniLM | 8.0% | 100.0% |
| Qwen3-VL | 96.0% | 100.0% |

## 各 Query 详情

### Query: '科幻' (科幻(中文))

相关标签: Alien Invasion, Artificial Intelligence, Cyberpunk, Dystopian Sci-Fi, Mecha, Sci-Fi, Sci-Fi Epic, Space Sci-Fi, Steampunk, Time Travel

**关键词匹配** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|

**MiniLM** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 588 | The Tale of The Princess Kaguya | x |
| 2 | 479 | 3-Iron | x |
| 3 | 915 | Your Name. | x |
| 4 | 712 | Yi Yi | x |
| 5 | 598 | Nobody Knows | x |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 670 | The Terminator | Artificial Intelligence,Cyberpunk,Dystopian Sci-Fi,Sci-Fi,Time Travel |
| 2 | 937 | Alien | Alien Invasion,Cyberpunk,Sci-Fi,Space Sci-Fi |
| 3 | 397 | Edge of Tomorrow | Alien Invasion,Dystopian Sci-Fi,Sci-Fi,Sci-Fi Epic,Time Travel |
| 4 | 276 | Brazil | Dystopian Sci-Fi,Sci-Fi,Sci-Fi Epic,Steampunk |
| 5 | 412 | District 9 | Alien Invasion,Sci-Fi,Sci-Fi Epic |

### Query: 'Sci-Fi' (Sci-Fi(英文))

相关标签: Alien Invasion, Artificial Intelligence, Cyberpunk, Dystopian Sci-Fi, Mecha, Sci-Fi, Sci-Fi Epic, Space Sci-Fi, Steampunk, Time Travel

**关键词匹配** — 命中 2/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 1 | Once Upon a Time... in Hollywood | x |
| 2 | 2 | Mission: Impossible - Dead Reckoning Part One | x |
| 3 | 3 | John Wick: Chapter 4 | x |
| 4 | 4 | Watchmen | Dystopian Sci-Fi,Sci-Fi |
| 5 | 5 | The Fifth Element | Sci-Fi,Sci-Fi Epic,Space Sci-Fi |

**MiniLM** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 875 | 2001: A Space Odyssey | Artificial Intelligence,Sci-Fi,Sci-Fi Epic,Space Sci-Fi |
| 2 | 432 | Solaris | Sci-Fi,Sci-Fi Epic,Space Sci-Fi |
| 3 | 387 | Arrival | Alien Invasion,Sci-Fi,Sci-Fi Epic |
| 4 | 74 | Ex Machina | Artificial Intelligence,Sci-Fi |
| 5 | 404 | E.T. the Extra-Terrestrial | Sci-Fi,Space Sci-Fi |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 937 | Alien | Alien Invasion,Cyberpunk,Sci-Fi,Space Sci-Fi |
| 2 | 397 | Edge of Tomorrow | Alien Invasion,Dystopian Sci-Fi,Sci-Fi,Sci-Fi Epic,Time Travel |
| 3 | 670 | The Terminator | Artificial Intelligence,Cyberpunk,Dystopian Sci-Fi,Sci-Fi,Time Travel |
| 4 | 875 | 2001: A Space Odyssey | Artificial Intelligence,Sci-Fi,Sci-Fi Epic,Space Sci-Fi |
| 5 | 276 | Brazil | Dystopian Sci-Fi,Sci-Fi,Sci-Fi Epic,Steampunk |

### Query: '爱情' (爱情(中文))

相关标签: Dark Romance, Feel-Good Romance, Holiday Romance, Romance, Romantic Comedy, Romantic Epic, Steamy Romance, Teen Romance, Tragic Romance

**关键词匹配** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|

**MiniLM** — 命中 2/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 588 | The Tale of The Princess Kaguya | x |
| 2 | 479 | 3-Iron | Feel-Good Romance,Romance |
| 3 | 915 | Your Name. | Romance |
| 4 | 712 | Yi Yi | x |
| 5 | 598 | Nobody Knows | x |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 219 | The Notebook | Romance,Romantic Epic |
| 2 | 867 | Eternal Sunshine of the Spotless Mind | Dark Romance,Romance |
| 3 | 750 | Barfi! | Romance |
| 4 | 617 | Dilwale Dulhania Le Jayenge | Romance,Romantic Comedy |
| 5 | 676 | In the Mood for Love | Dark Romance,Romance,Tragic Romance |

### Query: 'Romance' (Romance(英文))

相关标签: Dark Romance, Feel-Good Romance, Holiday Romance, Romance, Romantic Comedy, Romantic Epic, Steamy Romance, Teen Romance, Tragic Romance

**关键词匹配** — 命中 4/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 219 | The Notebook | Romance,Romantic Epic |
| 2 | 315 | Charade | Romance,Romantic Comedy |
| 3 | 321 | Cabaret | Romance,Tragic Romance |
| 4 | 400 | True Romance | Dark Romance,Romance |
| 5 | 616 | Sweet Smell of Success | x |

**MiniLM** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 676 | In the Mood for Love | Dark Romance,Romance,Tragic Romance |
| 2 | 362 | Head-On | Dark Romance,Romance |
| 3 | 464 | Talk to Her | Romance,Steamy Romance |
| 4 | 900 | Premam | Romance,Romantic Comedy |
| 5 | 696 | Before Sunset | Feel-Good Romance,Romance |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 565 | Roman Holiday | Romance,Romantic Comedy |
| 2 | 673 | Before Sunrise | Romance |
| 3 | 219 | The Notebook | Romance,Romantic Epic |
| 4 | 617 | Dilwale Dulhania Le Jayenge | Romance,Romantic Comedy |
| 5 | 400 | True Romance | Dark Romance,Romance |

### Query: '动作' (动作(中文))

相关标签: Action, Action Epic, Car Action, Kung Fu, Martial Arts, Wuxia

**关键词匹配** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|

**MiniLM** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 588 | The Tale of The Princess Kaguya | x |
| 2 | 479 | 3-Iron | x |
| 3 | 915 | Your Name. | x |
| 4 | 712 | Yi Yi | x |
| 5 | 598 | Nobody Knows | x |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 795 | Kill Bill: Vol. 1 | Action,Kung Fu,Martial Arts |
| 2 | 227 | Drive | Action,Car Action |
| 3 | 111 | First Blood | Action |
| 4 | 837 | Yojimbo | Action |
| 5 | 805 | Die Hard | Action |

### Query: 'Action' (Action(英文))

相关标签: Action, Action Epic, Car Action, Kung Fu, Martial Arts, Wuxia

**关键词匹配** — 命中 3/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 199 | Key Largo | Action |
| 2 | 227 | Drive | Action,Car Action |
| 3 | 519 | The Incredibles | Action |
| 4 | 797 | Taxi Driver | x |
| 5 | 873 | Toy Story | x |

**MiniLM** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 898 | Vikram | Action |
| 2 | 854 | Uri: The Surgical Strike | Action,Action Epic |
| 3 | 3 | John Wick: Chapter 4 | Action,Action Epic |
| 4 | 847 | Kantara | Action |
| 5 | 227 | Drive | Action,Car Action |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 227 | Drive | Action,Car Action |
| 2 | 805 | Die Hard | Action |
| 3 | 795 | Kill Bill: Vol. 1 | Action,Kung Fu,Martial Arts |
| 4 | 111 | First Blood | Action |
| 5 | 58 | Mission: Impossible - Fallout | Action,Action Epic |

### Query: '恐怖' (恐怖(中文))

相关标签: B-Horror, Body Horror, Folk Horror, Horror, Monster Horror, Psychological Horror, Slasher Horror, Splatter Horror, Supernatural Horror, Vampire Horror, Witch Horror, Zombie Horror

**关键词匹配** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|

**MiniLM** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 588 | The Tale of The Princess Kaguya | x |
| 2 | 479 | 3-Iron | x |
| 3 | 915 | Your Name. | x |
| 4 | 712 | Yi Yi | x |
| 5 | 598 | Nobody Knows | x |

**Qwen3-VL** — 命中 4/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 73 | Halloween | B-Horror,Horror,Slasher Horror |
| 2 | 189 | Wait Until Dark | x |
| 3 | 7 | The Others | Horror,Psychological Horror,Supernatural Horror |
| 4 | 548 | Rosemary's Baby | Horror,Psychological Horror,Supernatural Horror |
| 5 | 674 | The Exorcist | Body Horror,Horror,Psychological Horror,Supernatural Horror |

### Query: '喜剧' (喜剧(中文))

相关标签: Buddy Comedy, Comedy, Dark Comedy, Farce, High-Concept Comedy, Parody, Quirky Comedy, Raunchy Comedy, Romantic Comedy, Screwball Comedy, Sketch Comedy, Slapstick, Teen Comedy

**关键词匹配** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|

**MiniLM** — 命中 0/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 588 | The Tale of The Princess Kaguya | x |
| 2 | 479 | 3-Iron | x |
| 3 | 915 | Your Name. | x |
| 4 | 712 | Yi Yi | x |
| 5 | 598 | Nobody Knows | x |

**Qwen3-VL** — 命中 5/5

| # | Movie ID | 标题 | 命中标签 |
|---|----------|------|---------|
| 1 | 17 | Office Space | Comedy,Dark Comedy,Quirky Comedy |
| 2 | 57 | Airplane! | Comedy,Dark Comedy,Farce,Parody,Slapstick |
| 3 | 502 | Sullivan's Travels | Comedy,Screwball Comedy,Slapstick |
| 4 | 483 | Harvey | Comedy,Screwball Comedy |
| 5 | 230 | Ferris Bueller's Day Off | Buddy Comedy,Comedy,Teen Comedy |
