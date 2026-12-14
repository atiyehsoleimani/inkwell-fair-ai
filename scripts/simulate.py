"""Fill a running Blog Platform with demo data, through the public API only.

    uv run python scripts/simulate.py                 # API at http://localhost:8000
    uv run python scripts/simulate.py http://host:8000

Creates authors, posts, AI permissions, one plagiarist, one flooder, paying readers and their searches.
Every demo account uses the password "secret123". Safe to run twice: existing accounts are reused,
posts are only created once per author.
"""
import sys

import httpx

API = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
PASSWORD = "secret123"
client = httpx.Client(base_url=API, timeout=60)

POSTS = {
    "elena": [
        ("Strong passwords in practice",
         "A strong password is long, unique and stored in a password manager. Never reuse a password across sites, "
         "because one leaked database then opens every account. Turn on two factor login wherever it is offered, "
         "and prefer an authenticator app over text messages.", True),
        ("Spotting phishing emails",
         "Phishing emails copy the look of real companies and push you to act fast. Check the sender address, hover "
         "over every link before you click, and never type your login on a page you reached from an email. "
         "Banks do not ask for passwords by email.", True),
        ("My private notes on salaries",
         "These are private notes about salary negotiation that I do not want any AI assistant to read or reuse. "
         "Research the market range, name a number first and keep calm.", False),
    ],
    "farid": [
        ("How database indexes work",
         "A database index works like the index of a book. PostgreSQL builds a B-tree index so a query can jump to "
         "matching rows instead of scanning the whole table. Indexes speed up reads but slow down writes, so index "
         "the columns you filter and join on.", True),
        ("Vector search with pgvector",
         "pgvector stores embeddings as vectors inside PostgreSQL. A cosine distance query finds the chunks closest "
         "to a question vector, and an HNSW index keeps nearest neighbour search fast even with many rows.", True),
    ],
    "sara": [
        ("Fair pay for writers in the AI age",
         "When an AI assistant answers with the work of writers, the writers should be paid. A user centric model "
         "splits each reader subscription only among the authors whose texts answered that reader, so fake "
         "streams and bots cannot drain the shared pool.", True),
        ("Copyright and consent for AI",
         "Consent comes first: an author must opt in before an AI may use a text, and must be able to revoke that "
         "permission at any time. Revoking removes the text from the index immediately.", True),
    ],
}

# Ali copies Elena's password post with a few words changed (near copy) and Sara's post word for word (exact copy).
PLAGIARIST = ("ali", [
    ("Password tips",
     "A strong password is long, unique and stored in a password manager. Never reuse a password across sites, "
     "because one leaked database then opens every account. Turn on two factor login wherever it is offered, "
     "and prefer an authenticator app over SMS messages.", True),
    ("Paying writers fairly",
     "When an AI assistant answers with the work of writers, the writers should be paid. A user centric model "
     "splits each reader subscription only among the authors whose texts answered that reader, so fake "
     "streams and bots cannot drain the shared pool.", True),
])

# Bob floods the platform with the same post again and again.
FLOOD_TEXT = ("Buy cheap followers today. Best followers best price best service. Cheap followers for every account, "
              "fast delivery, cheap followers guaranteed.")
FLOODER = ("bob", [(f"Cheap followers #{i}", FLOOD_TEXT, True) for i in range(1, 6)])

READERS = {
    "lena": ["how do I make a strong password", "phishing email link check", "fair pay for writers"],
    "omid": ["database index postgresql", "vector search pgvector hnsw", "password manager two factor"],
    "nora": ["copyright consent revoke AI", "user centric subscription authors", "strong password reuse"],
}


def login(name: str) -> dict:
    email = f"{name}@demo.blog"
    client.post("/auth/register", json={"email": email, "username": name, "password": PASSWORD})  # 409 if it exists
    r = client.post("/auth/login", data={"username": email, "password": PASSWORD})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def write_posts(name: str, posts) -> None:
    headers = login(name)
    me = client.get("/auth/me", headers=headers).json()
    if client.get(f"/users/{me['id']}/posts", params={"limit": 1}).json():
        print(f"  {name}: posts already there, skipped")
        return
    for title, body, allowed in posts:
        post = client.post("/posts", json={"title": title, "body": body}, headers=headers).json()
        if allowed:
            client.put(f"/posts/{post['id']}/ai-permission", json={"allowed": True}, headers=headers)
    print(f"  {name}: {len(posts)} posts")


def main() -> None:
    print(f"API: {API}")
    client.get("/health").raise_for_status()

    print("1. Authors write posts and decide on AI permission")
    for name, posts in POSTS.items():
        write_posts(name, posts)
    print("2. A plagiarist and a flooder join")
    for name, posts in (PLAGIARIST, FLOODER):
        write_posts(name, posts)

    print("3. Integrity scan: repeated articles are found (text only, no identities)")
    print("  ", client.post("/admin/scan-duplicates", headers=login("elena")).json())

    print("4. Readers subscribe (demo payment) and ask questions")
    for name, questions in READERS.items():
        headers = login(name)
        client.post("/me/subscribe", headers=headers)
        for q in questions:
            hits = client.get("/search", params={"query": q, "limit": 4}, headers=headers).json()
            print(f"   {name}: '{q}' -> {len(hits)} chunks")

    print("5. Payouts (each reader pays 10.00 EUR, split only among the authors that reader used)")
    for p in client.get("/payouts", headers=login("lena")).json():
        print(f"   {p['username']:>6}: {p['cents'] / 100:6.2f} EUR")
    print("\nDone. Demo accounts: elena, farid, sara, ali, bob, lena, omid, nora  (password: secret123, email: <name>@demo.blog)")


if __name__ == "__main__":
    main()
