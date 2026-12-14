from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.contracts.user_repository import UserRepository
from app.use_cases.user_use_cases import UserUseCases, InvalidCredentialError
from app.repository.sqlalchemy_user_repository import SqlAlchemyUserRepository
from app.repository.sqlalchemy_post_repository import SqlAlchemyPostRepository
from app.repository.sqlalchemy_follow_repository import SqlAlchemyFollowRepository
from app.repository.sqlalchemy_like_repository import SqlAlchemyLikeRepository
from app.use_cases.like_use_cases import LikeUseCases
from app.contracts.like_repository import LikeRepository
from app.use_cases.post_use_cases import PostUseCases
from app.use_cases.follow_use_cases import FollowUseCases
from app.contracts.post_repository import PostRepository
from app.contracts.follow_repository import FollowRepository
from app.contracts.chunk_repository import ChunkRepository
from app.repository.sqlalchemy_chunk_repository import SqlAlchemyChunkRepository
from app.use_cases.indexing_use_cases import IndexingUseCases
from app.schemas.user import UserRead
from functools import lru_cache
from app.contracts.embedder import Embedder
from app.embedder.hashing_embedder import HashingEmbedder
from app.settings import settings
from app.use_cases.retrieval_use_cases import RetrievalUseCases
from app.use_cases.payout_use_cases import PayoutUseCases
from app.use_cases.duplicate_use_cases import DuplicateUseCases
from app.contracts.usage_repository import UsageRepository
from app.repository.sqlalchemy_usage_repository import SqlAlchemyUsageRepository


@lru_cache
def get_embedder() -> Embedder:
    if settings.embedder == "sentence-transformers":
        from app.embedder.sentence_transformer_embedder import SentenceTransformerEmbedder   # loads the big model
        return SentenceTransformerEmbedder()
    return HashingEmbedder()

def get_user_repository(session: Session=Depends(get_db)) -> UserRepository:
    return SqlAlchemyUserRepository(session)
    
def get_user_use_cases(repository: UserRepository=Depends(get_user_repository)) -> UserUseCases:
    return UserUseCases(repository)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
def get_current_user(
        token: str=Depends(oauth2_scheme),
        use_cases: UserUseCases=Depends(get_user_use_cases)
) -> UserRead:
    try:
        return use_cases.get_current_user(token)
    except InvalidCredentialError:
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"}, detail="Could not validate user's credential")

def get_post_repository(session: Session=Depends(get_db)) -> PostRepository:
    return SqlAlchemyPostRepository(session)


def get_follow_repository(session: Session=Depends(get_db)) -> FollowRepository:
    return SqlAlchemyFollowRepository(session)

def get_follow_use_cases(repository: FollowRepository=Depends(get_follow_repository),
                          user_repository: UserRepository=Depends(get_user_repository)) -> FollowUseCases:
    return FollowUseCases(repo=repository, user_repo=user_repository)


def get_like_repository(session: Session = Depends(get_db)) -> LikeRepository:
    return SqlAlchemyLikeRepository(session)


def get_like_use_cases(like_repository: LikeRepository = Depends(get_like_repository),
                       post_repository: PostRepository = Depends(get_post_repository)) -> LikeUseCases:
    return LikeUseCases(like_repo=like_repository, post_repo=post_repository)


def get_chunk_repository(session: Session=Depends(get_db)) -> ChunkRepository:
    return SqlAlchemyChunkRepository(session)

def get_indexing_use_cases(chunk_repository: ChunkRepository=Depends(get_chunk_repository), 
                           embedder: Embedder=Depends(get_embedder)) -> IndexingUseCases:
    return IndexingUseCases(chunk_repo=chunk_repository, embedder=embedder)

def get_post_use_cases(repository: PostRepository=Depends(get_post_repository),
                       user_repository: UserRepository=Depends(get_user_repository),
                       indexing_use_case: IndexingUseCases=Depends(get_indexing_use_cases)) -> PostUseCases:
    return PostUseCases(repo=repository, user_repo=user_repository, indexer=indexing_use_case)


def get_paid_user(user: UserRead = Depends(get_current_user)) -> UserRead:
    """Who are you? (401 from get_current_user)  +  May you? (403 here)"""
    if not UserUseCases.has_active_subscription(user):
        raise HTTPException(status_code=403, detail="Active subscription required")
    return user

def get_usage_repository(session: Session = Depends(get_db)) -> UsageRepository:
    return SqlAlchemyUsageRepository(session)

def get_retrieval_use_cases(chunk_repository: ChunkRepository = Depends(get_chunk_repository),
                            embedder: Embedder = Depends(get_embedder),
                            usage_repository: UsageRepository = Depends(get_usage_repository)) -> RetrievalUseCases:
    return RetrievalUseCases(chunk_repo=chunk_repository, embedder=embedder, usage_repo=usage_repository)

def get_payout_use_cases(usage_repository: UsageRepository = Depends(get_usage_repository)) -> PayoutUseCases:
    return PayoutUseCases(usage_repo=usage_repository)

def get_duplicate_use_cases(post_repository: PostRepository = Depends(get_post_repository),
                            chunk_repository: ChunkRepository = Depends(get_chunk_repository)) -> DuplicateUseCases:
    return DuplicateUseCases(post_repo=post_repository, chunk_repo=chunk_repository)
