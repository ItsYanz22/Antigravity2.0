import numpy as np
from typing import List
from backend.config.settings import settings

class Embedder:
    def __init__(self):
        self.model = None
        self.dimension = 384

    def _load_model(self):
        if self.model is None:
            if settings.demo_mode:
                print("[Embedder] DEMO_MODE active — using lightweight fallback embeddings (skipping sentence-transformers).")
                self.model = "fallback"
                return
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(settings.embedding_model_name)
                self.dimension = self.model.get_sentence_embedding_dimension()
            except Exception as e:
                print(f"[Embedder Warning] Could not load sentence-transformers ({e}). Using fallback pseudo-embeddings.")
                self.model = "fallback"

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        self._load_model()
        if self.model != "fallback" and hasattr(self.model, "encode"):
            embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            return embeddings.astype(np.float32)
        else:
            # Fallback deterministic bag-of-words hash embedding for offline speed
            embeddings = []
            for t in texts:
                vec = np.zeros(self.dimension, dtype=np.float32)
                words = t.lower().split()
                for w in words:
                    idx = hash(w) % self.dimension
                    vec[idx] += 1.0
                norm = np.linalg.norm(vec)
                if norm > 0:
                    vec /= norm
                embeddings.append(vec)
            return np.array(embeddings, dtype=np.float32)

embedder = Embedder()
