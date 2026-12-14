from app.attribution import post_shares
from app.contracts.chunk_repository import ChunkRepository
from app.contracts.embedder import Embedder
from app.contracts.usage_repository import UsageRepository
from app.schemas.chunk import ChunkHit


class EmptyQuestionError(Exception):
    detail = "Question must not be empty"


class RetrievalUseCases:
    def __init__(self, chunk_repo: ChunkRepository, embedder: Embedder, usage_repo: UsageRepository):
        self.chunk_repo = chunk_repo
        self.embedder = embedder
        self.usage_repo = usage_repo

    def retrieve(self, question: str, limit: int, reader_id: int) -> list[ChunkHit]:
        question = question.strip()
        if not question:
            raise EmptyQuestionError
        query_vector = self.embedder.embed([question])[0]     # a list in, a list out
        hits = self.chunk_repo.search(query_vector, limit)
        shares = post_shares(hits)                            # identity-blind attribution
        if shares:
            self.usage_repo.record(reader_id, shares)
        return hits