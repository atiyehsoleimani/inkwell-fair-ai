"""Rules for repeated articles. Text only: nothing here knows who wrote a post."""
import hashlib

NEAR_DISTANCE = 0.1      # two chunks closer than this count as "the same text" (cosine distance)
MIN_MATCH_SHARE = 0.8    # a post is a near copy if 80% of its chunks match ONE earlier post
FLAG_MIN_REPEATED = 3    # flag an author only from 3 repeated posts ...
FLAG_MIN_RATIO = 0.3     # ... and if at least 30% of their posts are repeats


def content_hash(body: str) -> str:
    """Same text -> same hash, even with different capital letters or spaces."""
    normalized = " ".join(body.lower().split())
    return hashlib.sha256(normalized.encode()).hexdigest()


def is_flagged(repeated: int, total: int) -> bool:
    return total > 0 and repeated >= FLAG_MIN_REPEATED and repeated / total >= FLAG_MIN_RATIO
