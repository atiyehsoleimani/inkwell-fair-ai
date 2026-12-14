import math
import re
import zlib

from app.contracts.embedder import Embedder
from app.models.chunk import EMBEDDING_DIM


class HashingEmbedder(Embedder):
    """Small offline embedder for demos: no download, instant start.
    Each word is hashed into one of 384 slots, so texts that share words get close vectors.
    It understands words, not meaning: switch to EMBEDDER=sentence-transformers for real semantic search."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            v = [0.0] * EMBEDDING_DIM
            for word in re.findall(r"\w+", text.lower()):
                if len(word) > 2:                                   # skip tiny words like "a", "to"
                    v[zlib.crc32(word.encode()) % EMBEDDING_DIM] += 1.0
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            if norm == 1.0 and not any(v):
                v[0] = 1.0                                          # never an all-zero vector
            vectors.append([x / norm for x in v])
        return vectors
