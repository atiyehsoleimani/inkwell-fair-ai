from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from app.models import Post, User
from app.contracts.post_repository import PostRepository
from app.schemas.post import PostRead

class SqlAlchemyPostRepository(PostRepository):

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, post_id: int) -> PostRead | None:
        
        post = self.session.get(Post, post_id)
        if post is not None:
            return PostRead.model_validate(post)
        else:
            return None

    def get_by_author(self, author_id: int, limit: int, offset: int) -> list[PostRead]:

        post_reads=[]
        posts = self.session.scalars(select(Post).where(Post.author_id == author_id).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit=limit).offset(offset=offset)).all()
        for post in posts:
            post_reads.append(PostRead.model_validate(post))
        return post_reads   

    def add(self, title: str, body: str, author_id: int) -> PostRead:

        post = Post(title=title, body=body, author_id=author_id)
        self.session.add(post)
        self.session.commit()
        self.session.refresh(post)
        return PostRead.model_validate(post)

    def edit(self, post_id: int, title: str | None, body: str | None) -> PostRead:
        post = self.session.get(Post, post_id)
        if body is not None:
            post.body = body
        if title is not None:
            post.title = title
        self.session.add(post)
        self.session.commit()
        self.session.refresh(post)
        return PostRead.model_validate(post)

    def delete(self, post_id: int):
        post = self.session.get(Post, post_id)
        self.session.delete(post)
        self.session.commit()

    def set_ai_allowed(self, post_id: int, allowed: bool) -> PostRead:
        post = self.session.get(Post, post_id)
        post.ai_allowed = allowed
        self.session.commit()
        self.session.refresh(post)
        return PostRead.model_validate(post)

    def latest(self, limit: int) -> list[PostRead]:
        posts = self.session.scalars(select(Post).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit)).all()
        return [PostRead.model_validate(post) for post in posts]

    def all_bodies(self) -> list[tuple[int, str]]:
        return [(post_id, body) for post_id, body in self.session.execute(select(Post.id, Post.body).order_by(Post.id))]

    def set_duplicates(self, duplicate_of: dict[int, int]) -> None:
        self.session.execute(update(Post).values(duplicate_of_id=None))
        for post_id, original_id in duplicate_of.items():
            self.session.execute(update(Post).where(Post.id == post_id).values(duplicate_of_id=original_id))
        self.session.commit()

    def count_repeated(self, author_id: int) -> tuple[int, int]:
        total, repeated = self.session.execute(
            select(func.count(), func.count(Post.duplicate_of_id)).where(Post.author_id == author_id)
        ).one()
        return total, repeated

    def count_repeated_all(self) -> list[tuple[int, str, int, int]]:
        stmt = (select(User.id, User.username, func.count(Post.id), func.count(Post.duplicate_of_id))
                .join(Post, Post.author_id == User.id)
                .group_by(User.id, User.username)
                .order_by(func.count(Post.duplicate_of_id).desc(), User.id))
        return [tuple(row) for row in self.session.execute(stmt)]
