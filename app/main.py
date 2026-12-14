from fastapi import FastAPI, Depends, APIRouter
from app.database import get_db
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.routes.auth import router as auth_router
from app.routes.posts import router as post_router
from app.routes.users import router as user_router
from app.routes.likes import router as like_router
from app.routes.search import router as search_router
from app.routes.billing import router as billing_router
from app.routes.duplicates import router as duplicate_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Blog Platform")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health(db: Session=Depends(get_db)):
    t = text("SELECT 1")
    db.execute(t)
    return {"status": "ok", "database": "ok"}

app.include_router(auth_router)
app.include_router(post_router)
app.include_router(user_router)
app.include_router(like_router)
app.include_router(search_router)
app.include_router(billing_router)
app.include_router(duplicate_router)

