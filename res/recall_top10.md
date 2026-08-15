# Top-10 召回对比：三种方法逐部电影明细

> 复现：`conda run -n movie-rec python backend/script/recall_top10_view.py`  
> 缓存：首次运行后 embedding 缓存在 `database/exp_minilm_embs.npz`、`database/exp_qwen_embs.npz`，后续秒级出结果

---

## 1. Query：科幻（中文）

### 关键词匹配（无 Embedding 基线）— 0/10
→ 空集，中文"科幻"不在任何英文文本中。

### MiniLM Top-10 — 0/10
| # | 命中 | 标题 | cosine | 标签 |
|---|------|------|--------|------|
| 1 | - | The Tale of The Princess Kaguya | 0.216 | Animation,Anime,Coming-of-Age,Fairy Tale,Hand-Drawn Animation,Iyashikei,Period Drama,Teen Drama,Teen Fantasy,Tragedy |
| 2 | - | Your Name. | 0.208 | Animation,Anime,Drama,Fantasy,Hand-Drawn Animation,Psychological Drama,Romance,Shōjo |
| 3 | - | Kiki's Delivery Service | 0.206 | Animation,Anime,Family,Fantasy,Hand-Drawn Animation,Iyashikei |
| 4 | - | 3-Iron | 0.201 | Crime,Drama,Feel-Good Romance,Romance |
| 5 | - | Yi Yi | 0.201 | Drama |
| 6 | - | Farewell My Concubine | 0.198 | Drama,Epic,Music,Period Drama,Political Drama,Romance,Romantic Epic,Tragic Romance,Workplace Drama |
| 7 | - | Ikiru | 0.198 | Drama,Psychological Drama,Tragedy |
| 8 | - | Nobody Knows | 0.197 | Coming-of-Age,Drama,Psychological Drama |
| 9 | - | Silenced | 0.192 | Crime,Drama,Thriller,Tragedy,True Crime |
| 10 | - | Black | 0.189 | Drama |

### Qwen3-VL Top-10 — 10/10
| # | 命中 | 标题 | cosine | 命中的科幻标签 |
|---|------|------|--------|---------------|
| 1 | ✅ | The Terminator | 0.547 | Artificial Intelligence,Cyberpunk,Dystopian Sci-Fi,Sci-Fi,Time Travel |
| 2 | ✅ | District 9 | 0.539 | Alien Invasion,Sci-Fi,Sci-Fi Epic |
| 3 | ✅ | Alien | 0.535 | Alien Invasion,Cyberpunk,Sci-Fi,Space Sci-Fi |
| 4 | ✅ | Brazil | 0.533 | Dystopian Sci-Fi,Sci-Fi,Sci-Fi Epic,Steampunk |
| 5 | ✅ | The Fifth Element | 0.522 | Sci-Fi,Sci-Fi Epic,Space Sci-Fi |
| 6 | ✅ | Children of Men | 0.519 | Dystopian Sci-Fi,Sci-Fi,Sci-Fi Epic |
| 7 | ✅ | Arrival | 0.516 | Alien Invasion,Sci-Fi,Sci-Fi Epic |
| 8 | ✅ | 2001: A Space Odyssey | 0.516 | Artificial Intelligence,Sci-Fi,Sci-Fi Epic,Space Sci-Fi |
| 9 | ✅ | The Day the Earth Stood Still | 0.515 | Alien Invasion,Sci-Fi,Space Sci-Fi |
| 10 | ✅ | Blade Runner | 0.506 | Artificial Intelligence,Cyberpunk,Dystopian Sci-Fi,Sci-Fi |

---

## 2. Query：Sci-Fi（英文）

### 关键词匹配 — 3/10
| # | 命中 | 标题 | 命中标签 |
|---|------|------|---------|
| 1 | ❌ | Once Upon a Time... in Hollywood | (字母碎片假阳性) |
| 2 | ❌ | Mission: Impossible - Dead Reckoning Part One | — |
| 3 | ❌ | John Wick: Chapter 4 | — |
| 4 | ✅ | Watchmen | Dystopian Sci-Fi,Sci-Fi |
| 5 | ✅ | The Fifth Element | Sci-Fi,Sci-Fi Epic,Space Sci-Fi |
| 6 | ❌ | Blue Is the Warmest Colour | — |
| 7 | ❌ | The Others | — |
| 8 | ❌ | Hell or High Water | — |
| 9 | ✅ | Minority Report | Cyberpunk,Dystopian Sci-Fi,Sci-Fi |
| 10 | ❌ | Anatomy of a Fall | — |

### MiniLM Top-10 — 9/10
（缺 #7 The Right Stuff，传记片而非科幻）

### Qwen3-VL Top-10 — 10/10
Alien → Terminator → District 9 → Brazil → Aliens → The Fifth Element → Blade Runner → The Day the Earth Stood Still → Metropolis → 2001

---

## 3. Query：爱情（中文）

### 关键词匹配 — 0/10 空集
### MiniLM Top-10 — 3/10
只有 Your Name. (#2, Romance) / 3-Iron (#4, Feel-Good Romance) / Farewell My Concubine (#6, Romance) 碰巧带 Romance 标签，其余 7 部仍是中日韩文艺片。

### Qwen3-VL Top-10 — 9/10
| # | 命中 | 标题 | cosine | 命中标签 |
|---|------|------|--------|---------|
| 1 | ✅ | The Notebook | 0.564 | Romance,Romantic Epic |
| 2 | ✅ | Eternal Sunshine... | 0.551 | Dark Romance,Romance |
| 3 | ✅ | Before Sunrise | 0.549 | Romance |
| 4 | ✅ | A Short Film About Love | 0.545 | Romance |
| 5 | ✅ | Dilwale Dulhania Le Jayenge | 0.545 | Romance,Romantic Comedy |
| 6 | ✅ | Barfi! | 0.544 | Romance |
| 7 | ✅ | The Broken Circle Breakdown | 0.538 | Romance,Tragic Romance |
| 8 | ❌ | Magnolia | 0.533 | Drama,Epic,Psychological Drama（评估漏标） |
| 9 | ✅ | In the Mood for Love | 0.530 | Dark Romance,Romance,Tragic Romance |
| 10 | ✅ | Amélie | 0.528 | Feel-Good Romance,Romance,Romantic Comedy |

---

## 4. Query：Romance（英文）

### 关键词匹配 — 6/10
✅ Notebook / Charade / Cabaret / True Romance / A Matter of Life and Death / Gone with the Wind  
❌ Sweet Smell of Success / Once Upon a Time in Hollywood / MI:DR1 / John Wick 4（字母假阳性）

### MiniLM Top-10 — 10/10
In the Mood for Love → Head-On → Talk to Her → Before Sunset → Notebook → Sunrise → Flipped → Premam → 3-Iron → Wild Strawberries

### Qwen3-VL Top-10 — 9/10
Roman Holiday → Before Sunrise → DDLJ → Notebook → The Broken Circle Breakdown → Dev.D → Amélie → True Romance → Lost in Translation（评估漏标，未打 Romance） → Eternal Sunshine

---

## 5. Query：动作（中文）

### 关键词匹配 — 0/10 空集
### MiniLM Top-10 — 0/10（中日韩十件套，完全无关）
### Qwen3-VL Top-10 — 10/10
Kill Bill Vol.1 → Drive → First Blood → Yojimbo → Die Hard → Mission: Impossible - Fallout → John Wick 4 → The Raid 2 → Mad Max: Fury Road → Oldboy

---

## 6. Query：Action（英文）

### 关键词匹配 — 6/10
✅ Key Largo / Drive / The Incredibles / Avengers: Endgame / MI:DR1 / John Wick 4  
❌ Taxi Driver / Toy Story / Judgment at Nuremberg / Once Upon a Time in Hollywood

### MiniLM Top-10 / Qwen3-VL Top-10 — 10/10

---

## 7. Query：恐怖（中文）

### 关键词匹配 — 0/10 空集
### MiniLM Top-10 — 0/10（中日韩十件套）
### Qwen3-VL Top-10 — 8/10
10 部影片全部是恐怖片经典，2 部因评估标签集漏标（The Exorcist 驱魔人 / Jacob's Ladder 异世浮生）未被记为命中。

---

## 8. Query：喜剧（中文）

### 关键词匹配 — 0/10 空集
### MiniLM Top-10 — 0/10（中日韩十件套）
### Qwen3-VL Top-10 — 10/10
| # | 标题 | 命中的 Comedy 子标签 |
|---|------|--------------------|
| 1 | Sullivan's Travels | Comedy,Screwball,Slapstick |
| 2 | Office Space | Comedy,Dark Comedy,Quirky Comedy |
| 3 | Airplane! | Comedy,Farce,Parody,Slapstick |
| 4 | Monty Python and the Holy Grail | Comedy,Farce,Parody,Sketch,Slapstick |
| 5 | Harvey | Comedy,Screwball |
| 6 | Dr. Strangelove | Comedy,Dark Comedy,Farce,Quirky |
| 7 | Ed Wood | Comedy,Dark Comedy,Quirky |
| 8 | Ferris Bueller's Day Off | Buddy Comedy,Comedy,Teen Comedy |
| 9 | My Cousin Vinny | Comedy |
| 10 | PK | Comedy,Quirky Comedy |
