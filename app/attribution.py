"""Fair payment rules. Identity-blind: these functions only see post ids and numbers, never authors."""
from app.schemas.chunk import ChunkHit


def post_shares(hits: list[ChunkHit]) -> dict[int, float]:
    """How much each post contributed to one search: similarity (1 - distance), summed per post,
    then scaled so the shares of one search add up to 1."""
    weights: dict[int, float] = {}
    for hit in hits:
        similarity = 1 - hit.distance
        if similarity > 0:                       # also skips NaN
            weights[hit.post_id] = weights.get(hit.post_id, 0.0) + similarity
    total = sum(weights.values())
    if total == 0:
        return {}
    return {post_id: w / total for post_id, w in weights.items()}


def split_cents(total_cents: int, weights: dict[int, float]) -> dict[int, int]:
    """Split money in whole cents so that no cent is lost or invented (largest remainder)."""
    weight_sum = sum(weights.values())
    exact = {key: total_cents * w / weight_sum for key, w in weights.items()}
    cents = {key: int(value) for key, value in exact.items()}
    left_over = total_cents - sum(cents.values())
    for key in sorted(exact, key=lambda k: exact[k] - cents[k], reverse=True)[:left_over]:
        cents[key] += 1
    return cents