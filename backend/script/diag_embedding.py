"""快速诊断 Qwen3-VL embedding 质量"""
import sys, os
sys.path.insert(0, r"d:\web\mr\backend")

import numpy as np
from sentence_transformers import SentenceTransformer
import chromadb

# 加载模型
print("Loading Qwen3-VL model...")
model = SentenceTransformer(r"d:\web\mr\models\Qwen3-VL-Embedding-2B", device="cuda")

# 编码不同查询
queries = ["Sci-Fi", "Romance", "Action", "科幻", "爱情", "动作"]
embs = {}
for q in queries:
    e = model.encode(q)
    embs[q] = e
    print(f"  '{q}' norm={np.linalg.norm(e):.4f}  first5={e[:5]}")

# 检查向量是否相同
print("\n--- Cosine similarity between queries ---")
for i, q1 in enumerate(queries):
    for j, q2 in enumerate(queries):
        if i < j:
            cos = np.dot(embs[q1], embs[q2]) / (np.linalg.norm(embs[q1]) * np.linalg.norm(embs[q2]))
            print(f"  cos('{q1}', '{q2}') = {cos:.4f}")

# ChromaDB 查询
print("\n--- ChromaDB query test ---")
client = chromadb.PersistentClient(path=r"d:\web\mr\database\chroma_db")
coll = client.get_or_create_collection(name="movie_collection", metadata={"hnsw:space": "cosine"})
print(f"ChromaDB count: {coll.count()}")

for q in ["Sci-Fi", "科幻"]:
    e = model.encode(q)
    res = coll.query(query_embeddings=[e.tolist()], n_results=5)
    print(f"\nQuery '{q}':")
    for meta, dist, doc in zip(res["metadatas"][0], res["distances"][0], res["documents"][0]):
        mid = meta.get("id", "?")
        doc_preview = (doc[:60] + "...") if len(doc) > 60 else doc
        print(f"  id={mid}  dist={dist:.4f}  doc={doc_preview}")
