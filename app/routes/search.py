from fastapi import APIRouter, Depends, HTTPException, Query
from app.dependencies import get_paid_user, get_retrieval_use_cases
from app.schemas.chunk import ChunkHit
from app.schemas.user import UserRead
from app.use_cases.retrieval_use_cases import RetrievalUseCases, EmptyQuestionError

router = APIRouter()


@router.get("/search")
def search(query: str = Query(min_length=1, max_length=500),
           limit: int = Query(default=5, ge=1, le=20),
           reader: UserRead = Depends(get_paid_user),                 # security: paid users only
           retrieval_use_case: RetrievalUseCases = Depends(get_retrieval_use_cases)) -> list[ChunkHit]:
    try:
        return retrieval_use_case.retrieve(question=query, limit=limit, reader_id=reader.id)
    except EmptyQuestionError as e:
        raise HTTPException(status_code=422, detail=e.detail)
