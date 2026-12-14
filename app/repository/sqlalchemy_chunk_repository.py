from sqlalchemy import delete, func, select
from sqlalchemy.orm import aliased
from sqlalchemy.orm import Session
from app.models import Chunk, Post
from app.contracts.chunk_repository import ChunkRepository
from app.schemas.chunk import ChunkHit

class SqlAlchemyChunkRepository(ChunkRepository):
    def __init__(self, session: Session):
        self.session = session

    def replace_for_post(self, post_id, drafts, vectors):
        self.session.execute(delete(Chunk).where(Chunk.post_id == post_id))
        for draft, vector in zip(drafts, vectors):
            self.session.add(Chunk(post_id=draft.post_id, author_id=draft.author_id,
                                   position=draft.position, text=draft.text, embedding=vector))
        self.session.commit()          # one commit: old chunks never mix with new ones

    def delete_for_post(self, post_id):
        self.session.execute(delete(Chunk).where(Chunk.post_id == post_id))
        self.session.commit()

    def search(self, query_vector, limit) -> list[ChunkHit]:
        distance = Chunk.embedding.cosine_distance(query_vector).label("distance")
        stmt = (
            select(Chunk.id.label("chunk_id"), Chunk.post_id, Chunk.position, Chunk.text, distance)
            .join(Post, Chunk.post_id == Post.id)
            .where(Post.ai_allowed.is_(True))          # copyright: only posts the author allowed
            .where(Post.duplicate_of_id.is_(None))     # repeats are never shown (or paid): only the original
            .order_by(distance, Chunk.id)
            .limit(limit)
        )
        # no author_id selected: the ranking is identity-blind
        return [ChunkHit(**row._mapping) for row in self.session.execute(stmt)]

    def near_duplicates(self, post_id, max_distance):
        total = self.session.scalar(select(func.count()).select_from(Chunk).where(Chunk.post_id == post_id))
        if not total:
            return []
        mine, other = aliased(Chunk), aliased(Chunk)
        distance = mine.embedding.cosine_distance(other.embedding)
        stmt = (
            select(other.post_id, func.count(func.distinct(mine.id)))
            .join(other, other.post_id < mine.post_id)          # only EARLIER posts can be the original
            .where(mine.post_id == post_id, distance < max_distance)
            .group_by(other.post_id)
            .order_by(other.post_id)
        )
        return [(other_post_id, matched / total) for other_post_id, matched in self.session.execute(stmt)]
