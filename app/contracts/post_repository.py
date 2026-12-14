from abc import ABC, abstractmethod
from app.schemas.post import PostRead


class PostRepository(ABC):
    @abstractmethod
    def get_by_id(self, id: int) -> PostRead | None:
        raise NotImplementedError

    @abstractmethod
    def get_by_author(self, author_id: int, limit: int, offset: int) -> list[PostRead]:
        raise NotImplementedError

    @abstractmethod
    def add(self, title: str, body: str, author_id: int) -> PostRead:
        raise NotImplementedError

    @abstractmethod
    def edit(self, post_id: int, title:str | None, body: str | None) -> PostRead:
        raise NotImplementedError
    @abstractmethod
    def delete(self, post_id: int):
        raise NotImplementedError

    @abstractmethod
    def set_ai_allowed(self, post_id: int, allowed: bool) -> PostRead:
        raise NotImplementedError

    @abstractmethod
    def latest(self, limit: int) -> list[PostRead]:
        raise NotImplementedError

    @abstractmethod
    def all_bodies(self) -> list[tuple[int, str]]:
        """(post_id, body) for every post, oldest first. No author: duplicate detection is text-only."""
        raise NotImplementedError

    @abstractmethod
    def set_duplicates(self, duplicate_of: dict[int, int]) -> None:
        """post_id -> original post_id. Every post not in the dict becomes an original again."""
        raise NotImplementedError

    @abstractmethod
    def count_repeated(self, author_id: int) -> tuple[int, int]:
        """(all posts of this author, how many of them are repeats)"""
        raise NotImplementedError

    @abstractmethod
    def count_repeated_all(self) -> list[tuple[int, str, int, int]]:
        """(author_id, username, posts, repeated) for every author"""
        raise NotImplementedError
