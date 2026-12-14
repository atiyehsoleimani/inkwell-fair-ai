from abc import ABC, abstractmethod


class UsageRepository(ABC):
    @abstractmethod
    def record(self, reader_id: int, post_shares: dict[int, float]) -> None:
        raise NotImplementedError

    @abstractmethod
    def shares_per_reader(self) -> list[tuple[int, int, float]]:
        """(reader_id, post_id, total share) — no author identity here."""
        raise NotImplementedError

    @abstractmethod
    def authors_of(self, post_ids: list[int]) -> dict[int, tuple[int, str]]:
        """post_id -> (author_id, username). The ONLY place identity is joined back."""
        raise NotImplementedError

    @abstractmethod
    def counts(self) -> dict[str, int]:
        """Numbers for the dashboard: posts, allowed posts, chunks, paid readers, uses, repeats."""
        raise NotImplementedError
