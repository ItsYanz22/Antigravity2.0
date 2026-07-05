import os
import pickle
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Tuple
from backend.rag.embedder import embedder

class VectorStore:
    def __init__(self):
        self.dimension = 384
        self.vectors: List[np.ndarray] = []
        self.metadata: List[Dict[str, Any]] = []
        self.faiss_index = None
        self._init_faiss()

    def _init_faiss(self):
        try:
            import faiss
            self.faiss_index = faiss.IndexFlatIP(self.dimension)
        except Exception:
            self.faiss_index = None

    def add_chunks(self, chunks: List[str], file_path: str, mtime: float):
        if not chunks:
            return

        embeddings = embedder.embed_texts(chunks)
        for idx, (chunk, emb) in enumerate(zip(chunks, embeddings)):
            # Normalize for cosine similarity
            norm = np.linalg.norm(emb)
            if norm > 0:
                emb = emb / norm

            self.vectors.append(emb)
            meta = {
                "file_path": file_path,
                "chunk_index": idx,
                "chunk_text": chunk,
                "mtime": mtime
            }
            self.metadata.append(meta)

            if self.faiss_index is not None:
                self.faiss_index.add(np.expand_dims(emb, axis=0))

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        if not self.vectors:
            return []

        query_emb = embedder.embed_texts([query])[0]
        norm = np.linalg.norm(query_emb)
        if norm > 0:
            query_emb = query_emb / norm

        if self.faiss_index is not None and self.faiss_index.ntotal > 0:
            scores, indices = self.faiss_index.search(np.expand_dims(query_emb, axis=0), min(top_k, len(self.vectors)))
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.metadata):
                    item = dict(self.metadata[idx])
                    item["score"] = float(score)
                    results.append(item)
            return results
        else:
            # Numpy cosine similarity fallback
            mat = np.array(self.vectors)
            scores = np.dot(mat, query_emb)
            top_indices = np.argsort(scores)[::-1][:top_k]
            results = []
            for idx in top_indices:
                item = dict(self.metadata[idx])
                item["score"] = float(scores[idx])
                results.append(item)
            return results

    def clear(self):
        self.vectors = []
        self.metadata = []
        self._init_faiss()

vector_store = VectorStore()
