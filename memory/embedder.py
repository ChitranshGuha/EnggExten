# memory/embedder.py
from sentence_transformers import SentenceTransformer
import numpy as np

# Loaded ONCE at import — loading the model is slow, so reuse the instance.
_model = SentenceTransformer("all-MiniLM-L6-v2")

def embed(text: str) -> list[float]:
    # TODO: vec = _model.encode(text)          → returns a numpy array
    #       return vec.tolist()                 → plain python list
    vec = _model.encode(text)
    return vec.tolist()

def cosine_similarity(a: list[float], b: list[float]) -> float:
    # TODO: cosine = dot(a,b) / (norm(a) * norm(b))
    #       a, b = np.array(a), np.array(b)
    #       return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
    a,b = np.array(a),np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

