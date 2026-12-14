import re
import zlib

import pytest

from app.contracts.embedder import Embedder
from app.dependencies import get_embedder
from app.duplicates import content_hash
from app.main import app
from app.models.chunk import EMBEDDING_DIM
from tests.conftest import register_and_login

LONG_TEXT = ("Strong passwords protect your account. Use a password manager, never reuse a password, "
             "turn on two factor login, and be careful with links in emails that ask for your login. "
             "Check the address of every site before you type anything secret.")
OTHER_TEXT = ("PostgreSQL indexes make queries faster. A B-tree index helps equality and range filters, "
              "while a vector index helps nearest neighbour search on embeddings in pgvector tables.")


class BagOfWordsEmbedder(Embedder):
    """Test stand-in for the real model: texts that share most words get close vectors."""
    def embed(self, texts):
        vectors = []
        for text in texts:
            v = [0.0] * EMBEDDING_DIM
            for word in re.findall(r"\w+", text.lower()):
                v[zlib.crc32(word.encode()) % EMBEDDING_DIM] += 1.0
            vectors.append(v)
        return vectors


@pytest.fixture
def words_client(client):
    previous = app.dependency_overrides[get_embedder]
    app.dependency_overrides[get_embedder] = lambda: BagOfWordsEmbedder()
    yield client
    app.dependency_overrides[get_embedder] = previous


def post(client, headers, title, body, allowed=True):
    post_id = client.post("/posts", json={"title": title, "body": body}, headers=headers).json()["id"]
    if allowed:
        client.put(f"/posts/{post_id}/ai-permission", json={"allowed": True}, headers=headers)
    return post_id


def scan(client, headers):
    return client.post("/admin/scan-duplicates", headers=headers).json()


def paid_reader(client):
    _, headers = register_and_login(client, "reader")
    client.post("/me/subscribe", headers=headers)
    return headers


# --- pure rule ---

def test_hash_ignores_case_and_spaces():
    assert content_hash("Hello   World") == content_hash("hello world")
    assert content_hash("Hello World") != content_hash("Hello there World")


# --- exact copies (hash) ---

def test_exact_copy_is_detected(words_client):
    mary_id, mary = register_and_login(words_client, "mary")
    ali_id, ali = register_and_login(words_client, "ali")
    post(words_client, mary, "Mine", LONG_TEXT, allowed=False)
    post(words_client, ali, "Copied", LONG_TEXT, allowed=False)

    assert scan(words_client, mary) == {"exact_copies": 1, "near_copies": 0}
    assert words_client.get(f"/users/{ali_id}/repetition", headers=mary).json()["repeated"] == 1
    assert words_client.get(f"/users/{mary_id}/repetition", headers=mary).json()["repeated"] == 0


# --- near copies (embeddings) ---

def test_near_copy_is_detected_and_only_original_is_found(words_client):
    _, mary = register_and_login(words_client, "mary")
    _, ali = register_and_login(words_client, "ali")
    original = post(words_client, mary, "Passwords", LONG_TEXT)
    post(words_client, ali, "Passwords", LONG_TEXT.replace("careful", "very careful"))

    assert scan(words_client, mary) == {"exact_copies": 0, "near_copies": 1}
    reader = paid_reader(words_client)
    hits = words_client.get("/search", params={"query": "password manager"}, headers=reader).json()
    assert {h["post_id"] for h in hits} == {original}


def test_different_posts_are_not_flagged(words_client):
    _, mary = register_and_login(words_client, "mary")
    _, ali = register_and_login(words_client, "ali")
    post(words_client, mary, "Passwords", LONG_TEXT)
    post(words_client, ali, "Indexes", OTHER_TEXT)

    assert scan(words_client, mary) == {"exact_copies": 0, "near_copies": 0}


def test_copy_is_not_paid(words_client):
    _, mary = register_and_login(words_client, "mary")
    _, ali = register_and_login(words_client, "ali")
    post(words_client, mary, "Passwords", LONG_TEXT)
    post(words_client, ali, "Passwords", LONG_TEXT.replace("careful", "very careful"))
    scan(words_client, mary)

    reader = paid_reader(words_client)
    words_client.get("/search", params={"query": "password manager"}, headers=reader)
    payouts = words_client.get("/payouts", headers=reader).json()
    assert {p["username"]: p["cents"] for p in payouts} == {"mary": 1000}


# --- flagging authors ---

def test_flooding_author_is_flagged(words_client):
    mary_id, mary = register_and_login(words_client, "mary")
    for i in range(4):
        post(words_client, mary, f"Same again {i}", LONG_TEXT, allowed=False)
    scan(words_client, mary)

    report = words_client.get(f"/users/{mary_id}/repetition", headers=mary).json()
    assert report == {"author_id": mary_id, "posts": 4, "repeated": 3, "ratio": 0.75, "flagged": True}


def test_one_double_post_is_not_flagged(words_client):
    mary_id, mary = register_and_login(words_client, "mary")
    post(words_client, mary, "Oops", LONG_TEXT, allowed=False)
    post(words_client, mary, "Oops again", LONG_TEXT, allowed=False)
    post(words_client, mary, "Indexes", OTHER_TEXT, allowed=False)
    scan(words_client, mary)

    report = words_client.get(f"/users/{mary_id}/repetition", headers=mary).json()
    assert report["repeated"] == 1 and report["flagged"] is False
