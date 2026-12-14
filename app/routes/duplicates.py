from fastapi import APIRouter, Depends
from app.dependencies import get_current_user, get_duplicate_use_cases
from app.schemas.duplicate import AuthorRepetition, RepetitionReport, ScanResult
from app.schemas.user import UserRead
from app.use_cases.duplicate_use_cases import DuplicateUseCases

router = APIRouter()


@router.post("/admin/scan-duplicates")
def scan_duplicates(user: UserRead = Depends(get_current_user),
                    duplicate_use_cases: DuplicateUseCases = Depends(get_duplicate_use_cases)) -> ScanResult:
    """Runs as a batch. (Later: admins only.)"""
    return duplicate_use_cases.scan()


@router.get("/admin/repetition")
def repetition_all(user: UserRead = Depends(get_current_user),
                   duplicate_use_cases: DuplicateUseCases = Depends(get_duplicate_use_cases)) -> list[AuthorRepetition]:
    return duplicate_use_cases.repetition_all()


@router.get("/users/{user_id}/repetition")
def repetition(user_id: int, user: UserRead = Depends(get_current_user),
               duplicate_use_cases: DuplicateUseCases = Depends(get_duplicate_use_cases)) -> RepetitionReport:
    return duplicate_use_cases.repetition(user_id)
