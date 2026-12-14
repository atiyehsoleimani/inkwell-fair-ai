# STEP 1 of retrieval (3a. vector search)
#
# Mission: the shape of ONE search result that travels through the BLIND path
# (retrieval -> generation -> attribution).
#
# Fairness rule: "The model never sees author identity.
#                 Identity is joined back only after attribution."
# -> enforce it by STRUCTURE: this schema has NO author field at all.
#
# TODO: class ChunkHit(BaseModel)
#   - chunk_id: int      # the only key we need later to join back the author
#   - post_id: int       # not identity; useful to limit hits per post
#   - position: int      # order of the chunk inside its post
#   - text: str          # what the model will read
#   - distance: float    # from pgvector <=> (smaller = closer)
#
# TODO: model_config = ConfigDict(extra="forbid")
#   so nobody can sneak author_id / username / email in later.
#
# DECIDE: return `distance` or a `score = 1 - distance` (bigger = better)?
#   Write down why you chose one.
#
# Do NOT add: author_id, username, email, post title with author name.
from pydantic import BaseModel, ConfigDict

class ChunkHit(BaseModel):

    model_config = ConfigDict(extra="forbid", from_attributes=True) #   so nobody can sneak author_id / username / email in later.
    chunk_id: int
    post_id: int
    position: int
    text: str
    distance: float
    



