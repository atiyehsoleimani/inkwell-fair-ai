from abc import ABC, abstractmethod
from app.chunking import ChunkDraft
from app.schemas.chunk import ChunkHit

class ChunkRepository(ABC):
    @abstractmethod
    def replace_for_post(self, post_id: int, drafts: list[ChunkDraft], vectors: list[list[float]]) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete_for_post(self, post_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(self, query_vector: list[float], limit: int) -> list[ChunkHit]:
        raise NotImplementedError

    @abstractmethod
    def near_duplicates(self, post_id: int, max_distance: float) -> list[tuple[int, float]]:
        """(earlier post id, share of this post's chunks that have a very close chunk in that post)"""
        raise NotImplementedError
