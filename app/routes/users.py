from fastapi import Depends, APIRouter, HTTPException, Query
from app.use_cases.user_use_cases import UserUseCases
from app.dependencies import get_current_user,get_follow_use_cases, get_user_use_cases
from app.schemas.user import AuthorRead, UserRead
from app.use_cases.follow_use_cases import FollowUseCases, UserNotFoundError, SelfFollowError,FollowAlreadyExistsError
from app.use_cases.follow_use_cases import NotFollowingError, SelfUnfollowError 

router = APIRouter()

@router.post("/users/{user_id}/follow", status_code=204)
def create_follow(user_id: int, user: UserRead=Depends(get_current_user), follow_use_cases: FollowUseCases=Depends(get_follow_use_cases)):
    follower_id = user.id
    followed_id = user_id
    try:
        follow_use_cases.follow(follower_id, followed_id)
    except UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)
    except SelfFollowError as e:
        raise HTTPException(status_code=400, detail=e.detail)
    except FollowAlreadyExistsError as e: 
        raise HTTPException(status_code=409, detail=e.detail) #confilict

@router.get("/me/following")
def list_following(limit: int = Query(default=5, ge=1, le=15),offset: int = Query(default=0, ge=0),
                   user: UserRead=Depends(get_current_user), 
                   follow_use_cases: FollowUseCases=Depends(get_follow_use_cases)) -> list[UserRead]:
    return follow_use_cases.list_following(user_id=user.id, limit=limit, offset=offset)
   

@router.delete("/users/{user_id}/follow", status_code=204)
def unfollow(user_id: int, user: UserRead=Depends(get_current_user), 
            follow_use_cases: FollowUseCases=Depends(get_follow_use_cases)):
    
    follower_id = user.id
    followed_id = user_id
    try:
        follow_use_cases.unfollow(follower_id=follower_id, followed_id=followed_id)
    except NotFollowingError as e:
        raise HTTPException(status_code=404, detail=e.detail)
    except SelfUnfollowError as e:
        raise HTTPException(status_code=400, detail=e.detail)


@router.get("/authors")
def list_authors(user_use_cases: UserUseCases = Depends(get_user_use_cases)) -> list[AuthorRead]:
    """Public: names of everyone who has written a post (for the reading app)."""
    return user_use_cases.list_authors()
