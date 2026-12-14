from app.attribution import post_shares, split_cents
from app.schemas.chunk import ChunkHit
from tests.conftest import register_and_login


def hit(post_id, distance):
    return ChunkHit(chunk_id=post_id, post_id=post_id, position=0, text="t", distance=distance)


def paid_reader(client, name="reader"):
    _, headers = register_and_login(client, name)
    assert client.post("/me/subscribe", headers=headers).status_code == 200
    return headers


def allowed_post(client, headers, title):
    post_id = client.post("/posts", json={"title": title, "body": "Some text"}, headers=headers).json()["id"]
    client.put(f"/posts/{post_id}/ai-permission", json={"allowed": True}, headers=headers)
    return post_id


# --- fair payment: pure rules, no database ---

def test_no_cent_is_lost():
    cents = split_cents(1000, {1: 1.0, 2: 1.0, 3: 1.0})
    assert sum(cents.values()) == 1000
    assert sorted(cents.values()) == [333, 333, 334]


def test_closer_post_gets_bigger_share():
    shares = post_shares([hit(1, 0.2), hit(2, 0.6)])
    assert shares[1] > shares[2]
    assert abs(sum(shares.values()) - 1) < 1e-9


def test_search_results_carry_no_author_identity():
    assert not {"author_id", "username", "email"} & set(ChunkHit.model_fields)


# --- security ---

def test_search_needs_login(client):
    assert client.get("/search", params={"query": "hello"}).status_code == 401


def test_search_needs_subscription(client):
    _, headers = register_and_login(client, "mary")
    assert client.get("/search", params={"query": "hello"}, headers=headers).status_code == 403


def test_subscription_cannot_be_set_at_register(client):
    response = client.post("/auth/register", json={"email": "x@test.com", "username": "xxx",
                                                   "password": "secret123", "paid_until": "2099-01-01T00:00:00Z"})
    assert response.status_code == 201
    assert response.json()["paid_until"] is None


# --- copyright ---

def test_search_returns_only_ai_allowed_posts(client):
    _, mary = register_and_login(client, "mary")
    allowed = allowed_post(client, mary, "Allowed")
    client.post("/posts", json={"title": "Not allowed", "body": "Secret"}, headers=mary)
    reader = paid_reader(client)

    post_ids = {h["post_id"] for h in client.get("/search", params={"query": "text"}, headers=reader).json()}
    assert post_ids == {allowed}


def test_revoked_post_disappears_from_search(client):
    _, mary = register_and_login(client, "mary")
    post_id = allowed_post(client, mary, "Mine")
    reader = paid_reader(client)
    assert len(client.get("/search", params={"query": "text"}, headers=reader).json()) == 1

    client.put(f"/posts/{post_id}/ai-permission", json={"allowed": False}, headers=mary)
    assert client.get("/search", params={"query": "text"}, headers=reader).json() == []


# --- fair payment: end to end ---

def test_reader_fee_is_split_between_used_authors(client):
    _, mary = register_and_login(client, "mary")
    _, ali = register_and_login(client, "ali")
    allowed_post(client, mary, "Mary's post")
    allowed_post(client, ali, "Ali's post")
    reader = paid_reader(client)

    client.get("/search", params={"query": "text"}, headers=reader)
    payouts = client.get("/payouts", headers=reader).json()

    assert {p["username"]: p["cents"] for p in payouts} == {"mary": 500, "ali": 500}
    assert sum(p["cents"] for p in payouts) == 1000


def test_my_earnings_shows_only_my_own_money(client):
    _, mary = register_and_login(client, "mary")
    _, ali = register_and_login(client, "ali")
    mary_post = allowed_post(client, mary, "Mary's post")
    allowed_post(client, ali, "Ali's post")
    reader = paid_reader(client)
    client.get("/search", params={"query": "text"}, headers=reader)

    mine = client.get("/me/earnings", headers=mary).json()
    assert mine == {"cents": 500, "posts": [{"post_id": mary_post, "cents": 500}]}
    assert client.get("/me/earnings", headers=reader).json() == {"cents": 0, "posts": []}
    assert client.get("/me/earnings").status_code == 401


def test_my_spending_shows_where_my_fee_went(client):
    _, mary = register_and_login(client, "mary")
    _, ali = register_and_login(client, "ali")
    allowed_post(client, mary, "Mary's post")
    allowed_post(client, ali, "Ali's post")
    reader = paid_reader(client)
    other = paid_reader(client, "other")
    client.get("/search", params={"query": "text"}, headers=reader)

    spent = client.get("/me/spending", headers=reader).json()
    assert spent["fee_cents"] == 1000
    assert {p["username"]: p["cents"] for p in spent["posts"]} == {"mary": 500, "ali": 500}
    assert client.get("/me/spending", headers=other).json()["posts"] == []
    assert client.get("/me/spending").status_code == 401
