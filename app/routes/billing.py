from fastapi import APIRouter, Depends
from app.dependencies import get_current_user, get_payout_use_cases, get_user_use_cases
from app.schemas.payout import AuthorPayout, MyEarnings, MySpending, Stats
from app.schemas.user import UserRead
from app.use_cases.payout_use_cases import PayoutUseCases
from app.use_cases.user_use_cases import UserUseCases

router = APIRouter()


@router.post("/me/subscribe")
def subscribe(user: UserRead = Depends(get_current_user),
              user_use_cases: UserUseCases = Depends(get_user_use_cases)) -> UserRead:
    """DEMO ONLY: marks you as paid for 30 days. No real money moves."""
    return user_use_cases.subscribe(user.id)


@router.get("/payouts")
def payouts(user: UserRead = Depends(get_current_user),
            payout_use_cases: PayoutUseCases = Depends(get_payout_use_cases)) -> list[AuthorPayout]:
    return payout_use_cases.payouts()


@router.get("/me/earnings")
def my_earnings(user: UserRead = Depends(get_current_user),
                payout_use_cases: PayoutUseCases = Depends(get_payout_use_cases)) -> MyEarnings:
    """Your own earnings as an author. The id comes from your token, so nobody can read someone else's."""
    return payout_use_cases.earnings(user.id)


@router.get("/me/spending")
def my_spending(user: UserRead = Depends(get_current_user),
                payout_use_cases: PayoutUseCases = Depends(get_payout_use_cases)) -> MySpending:
    """Where your own subscription went, as a reader. The id comes from your token."""
    return payout_use_cases.spending(user.id)


@router.get("/stats")
def stats(payout_use_cases: PayoutUseCases = Depends(get_payout_use_cases)) -> Stats:
    """Public numbers for the dashboard. Totals only, nothing personal."""
    return payout_use_cases.stats()
