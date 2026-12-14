import os
os.environ["DATABASE_URL"] = "postgresql+psycopg://blog:blog@localhost:5432/blog_test"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.database import engine
from app.contracts.embedder import Embedder
from app.dependencies import get_embedder
from app.models.chunk import EMBEDDING_DIM


class FakeEmbedder(Embedder):
    """Stands in for the real model in tests: fast, offline, one vector per text."""
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] + [0.0] * (EMBEDDING_DIM - 1) for _ in texts]   # same non-zero vector: every chunk matches


app.dependency_overrides[get_embedder] = lambda: FakeEmbedder()


@pytest.fixture
def client():
    yield TestClient(app)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE usages, chunks, likes, follows, posts, users RESTART IDENTITY CASCADE"))


def register_and_login(client, name):
    email = f"{name}@test.com"
    password = "secret123"

    client.post("/auth/register", json={
        "email": email,
        "username": name,
        "password": password,
    })

    response = client.post("/auth/login", data={
        "username": email,
        "password": password,
    })
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/auth/me", headers=headers).json()
    return me["id"], headers