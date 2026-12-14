from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import Chunk, Post, Usage, User
from app.contracts.usage_repository import UsageRepository


class SqlAlchemyUsageRepository(UsageRepository):
    def __init__(self, session: Session):
        self.session = session

    def record(self, reader_id, post_shares):
        for post_id, weight in post_shares.items():
            self.session.add(Usage(reader_id=reader_id, post_id=post_id, weight=weight))
        self.session.commit()

    def shares_per_reader(self):
        stmt = select(Usage.reader_id, Usage.post_id, func.sum(Usage.weight)).group_by(Usage.reader_id, Usage.post_id)
        return [(reader_id, post_id, float(total)) for reader_id, post_id, total in self.session.execute(stmt)]

    def authors_of(self, post_ids):
        stmt = select(Post.id, User.id, User.username).join(User, Post.author_id == User.id).where(Post.id.in_(post_ids))
        return {post_id: (author_id, username) for post_id, author_id, username in self.session.execute(stmt)}

    def counts(self):
        def count(stmt):
            return self.session.scalar(stmt) or 0
        return {
            "posts": count(select(func.count()).select_from(Post)),
            "ai_allowed_posts": count(select(func.count()).select_from(Post).where(Post.ai_allowed.is_(True))),
            "chunks": count(select(func.count()).select_from(Chunk)),
            "repeated_posts": count(select(func.count()).select_from(Post).where(Post.duplicate_of_id.is_not(None))),
            "paying_readers": count(select(func.count(func.distinct(Usage.reader_id)))),
            "uses": count(select(func.count()).select_from(Usage)),
        }
