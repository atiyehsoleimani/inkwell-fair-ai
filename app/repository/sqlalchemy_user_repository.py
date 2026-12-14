from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import User, Follow, Post
from app.contracts.user_repository import UserRepository
from app.schemas.user import AuthorRead, UserInDB, UserRead


class SqlAlchemyUserRepository(UserRepository):

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, id: int) -> UserRead | None:
        session = self.session
        user = session.get(User, id)
        if user is not None:
            return UserRead.model_validate(user)
        else:
            return None

    def get_by_email(self, email: str) -> UserInDB | None:
        user = self.session.scalar(select(User).where(User.email==email))

        if user is not None:
            return UserInDB.model_validate(user)
        else:
            return None

    def get_by_username(self, username: str) -> UserRead | None:
        user = self.session.scalar(select(User).where(User.username==username))

        if user is not None:
            return UserRead.model_validate(user)
        else:
            return None

    def add(self, email: str, username: str, hashed_password: str) -> UserRead:
        session = self.session
        user = User(email=email, username=username, hashed_password=hashed_password)
        session.add(user)
        session.commit()
        session.refresh(user)
        return UserRead.model_validate(user)

    def set_paid_until(self, user_id: int, paid_until) -> UserRead:
        user = self.session.get(User, user_id)
        user.paid_until = paid_until
        self.session.commit()
        self.session.refresh(user)
        return UserRead.model_validate(user)

    def list_authors(self) -> list[AuthorRead]:
        stmt = (select(User.id, User.username, func.count(Post.id))
                .join(Post, Post.author_id == User.id)
                .group_by(User.id, User.username)
                .order_by(func.count(Post.id).desc(), User.id))
        return [AuthorRead(id=i, username=u, posts=n) for i, u, n in self.session.execute(stmt)]
