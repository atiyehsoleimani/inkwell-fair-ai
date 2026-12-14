# Inkwell

**A blogging platform where AI asks writers first, and pays them when it uses their words.**

Readers ask a question and Inkwell finds the passages that answer it, but only in stories whose
authors said yes. Each member's 10 € fee is then split among the authors whose stories answered
*that* member.

This is my final project for the ReDI Back-end Development course (Autumn 2026).

## The idea

AI assistants learn from what people write, but the writers are usually not asked and not paid.
Inkwell tries a fairer way:

1. **Consent first.** Every story starts private to the AI. The author can allow it story by
   story and change their mind at any time. Revoking removes the text from the search index at once.
2. **Fair pay.** A member's fee goes only to the stories that answered that member's questions.
   Better matches get a bigger share, and no cent is lost in rounding.
3. **No favourites.** Ranking and payment only see texts and numbers, never who wrote them.
   Names are added back at the very end.
4. **Only the original counts.** A scan finds exact and near copies. From then on they no longer
   appear in answers, so they cannot earn from new questions.

```
author allows the story -> split into chunks -> vectors in PostgreSQL (pgvector)
member asks a question  -> closest passages  -> share per story -> share per author
```

**What is not real yet:** becoming a member is a demo, so no real money moves. The assistant shows
the matching passages; it does not write its own answer. Payouts cover all time, not single months.

## Features

- **Ask Inkwell AI**: semantic search over the stories that authors allowed, for members only.
- **Earnings and spending**: authors see what each story earned, members see where their fee went.
- **Copy detection** by text hash and by vector similarity. Authors who repeat a lot are flagged.
- **Posts**: create, read, edit and delete. Only the author can change a post (others get `403`).
- **Follow and like** other people and their posts.
- **Register and log in** with JWT. Passwords are saved only as an Argon2 hash.
- **78 unit and integration tests** with a separate test database.

## Tech stack

| What | Tool |
|---|---|
| Language | Python 3.12 |
| Web framework | FastAPI |
| Database | PostgreSQL 16 + pgvector |
| ORM | SQLAlchemy 2 |
| Migrations | Alembic |
| Validation | Pydantic |
| Embeddings | sentence-transformers, or a small offline embedder for demos |
| Passwords | pwdlib (Argon2) |
| Tokens | PyJWT |
| Tests | pytest + FastAPI TestClient |
| Package manager | uv |

## Why PostgreSQL?

My data has clear relations: a post belongs to a user, and a follow connects two users.
A relational database fits this very well. With PostgreSQL the database itself protects
the data, even if my code has a bug:

- **Foreign keys**: a post cannot point to a user that does not exist.
- **`ON DELETE RESTRICT`**: a user who still has posts cannot be deleted by accident.
- **Composite primary key** on `follows (follower_id, followed_id)`: you cannot follow
  the same person twice, even if two requests come at the same time (double click).
- **`CHECK` constraint**: you cannot follow yourself.
- **Indexes** on `posts.author_id` and `follows.followed_id` make the most common
  queries fast.

With the **pgvector** extension, the text vectors live in the same database as the posts. One query
can search by meaning and check the author's permission at the same time.

PostgreSQL is also free.

## Project structure

I split the code into layers. Each layer has one job:

```
app/
├── routes/        # HTTP: paths, status codes, turning errors into HTTP answers
├── use_cases/     # the rules (for example: only the author can delete a post)
├── contracts/     # abstract classes: what the use cases need from storage
├── repository/    # SQLAlchemy code that really talks to the database
├── models/        # the database tables (SQLAlchemy models)
├── schemas/       # Pydantic models for input and output (UserCreate, PostRead, ...)
├── embedder/      # turns text into vectors (offline demo version or the real model)
├── chunking.py    # splits a story into small passages
├── attribution.py # fair split of shares and cents, knows no authors
├── duplicates.py  # rules for copied stories
├── dependencies.py  # connects everything with FastAPI Depends
├── security.py    # password hashing and JWT tokens
├── database.py    # engine, sessions, get_db
├── settings.py    # reads the .env file
└── main.py        # creates the FastAPI app
migrations/        # Alembic migrations
tests/             # pytest tests
ui/                # web pages: app.html (Inkwell) and two demo dashboards
scripts/           # demo data
bruno/             # Bruno requests (API client)
postman/           # Postman collection
```

A request goes like this:
`route → use case → contract → repository → database`.
The use cases only know the contracts, not SQLAlchemy. This makes them easier to test
and to change later.

## Installation

### 1. What you need

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL 16 with the [pgvector](https://github.com/pgvector/pgvector) extension.
  I use [Postgres.app](https://postgresapp.com/) on my Mac.

### 2. Get the code

```bash
git clone https://github.com/atiyehsoleimani/inkwell-fair-ai.git
cd inkwell-fair-ai
uv sync
```

### 3. Create the databases

Open `psql` as the `postgres` user and run:

```sql
CREATE USER blog WITH PASSWORD 'blog';
CREATE DATABASE blog OWNER blog;
CREATE DATABASE blog_test OWNER blog;
\c blog
CREATE EXTENSION IF NOT EXISTS vector;
\c blog_test
CREATE EXTENSION IF NOT EXISTS vector;
```

`blog` is for the app, `blog_test` is only for the tests.

### 4. Create the `.env` file

Copy the example file and change the values:

```bash
cp .env.example .env
```

```
DATABASE_URL=postgresql+psycopg://blog:blog@localhost:5432/blog
SECRET_KEY=put-a-long-random-text-here
ACCESS_TOKEN_EXPIRE_MINUTES=30
EMBEDDER=demo
```

`EMBEDDER=demo` starts at once but only matches words. `EMBEDDER=sentence-transformers` searches by
meaning and works in many languages; it downloads a model the first time.

### 5. Create the tables

```bash
uv run alembic upgrade head
DATABASE_URL=postgresql+psycopg://blog:blog@localhost:5432/blog_test uv run alembic upgrade head
```

The first line is for the app database, the second one for the test database.

### 6. Start the app

```bash
uv run fastapi dev app/main.py
```

The API runs on `http://127.0.0.1:8000`.
Check it: `http://127.0.0.1:8000/health` should answer `{"status": "ok", "database": "ok"}`.

## How to use it

### Swagger

Open **http://127.0.0.1:8000/docs**.

1. `POST /auth/register` to create a user.
2. Click the **Authorize** button. Write your **email** in the `username` field and your password.
3. Now you can call all routes that need a login (they have a lock icon).

### Inkwell in the browser

1. Start the API (see above).
2. Optional: fill it with demo authors, readers and stories. Use this only on a local database,
   because all demo accounts share one simple password: `uv run python scripts/simulate.py`
3. Open `ui/app.html` in the browser (double click).

There are two more pages: `ui/fair-ai.html` shows the consent and payment flow with payouts and
copy detection, and `ui/index.html` shows every request and answer from the API.

### Endpoints

**Auth**

| Method | Path | Login | Answers |
|---|---|---|---|
| POST | `/auth/register` | no | 201, 409 (email or username taken), 422 |
| POST | `/auth/login` | no | 200 (token), 401 |
| GET | `/auth/me` | yes | 200, 401 |

**Posts**

| Method | Path | Login | Answers |
|---|---|---|---|
| POST | `/posts` | yes | 201, 401, 422 |
| GET | `/posts?limit=30` | no | 200 (newest first), 422 |
| GET | `/posts/{post_id}` | no | 200, 404 |
| GET | `/users/{user_id}/posts?limit=5&offset=0` | no | 200, 404 (user not found), 422 |
| PATCH | `/posts/{post_id}` | yes, only author | 200, 401, 403, 404, 422 |
| DELETE | `/posts/{post_id}` | yes, only author | 204, 401, 403, 404 |

For the posts of one user, `limit` is 5 by default and can be 1 to 15.

**Follow**

| Method | Path | Login | Answers |
|---|---|---|---|
| POST | `/users/{user_id}/follow` | yes | 204, 400 (yourself), 404, 409 (already following) |
| DELETE | `/users/{user_id}/follow` | yes | 204, 400, 404 (not following) |
| GET | `/me/following?limit=5&offset=0` | yes | 200, 401 |
| GET | `/authors` | no | 200, everyone who has written a post |

**Likes**

| Method | Path | Login | Answers |
|---|---|---|---|
| POST | `/posts/{post_id}/like` | yes | 204, 401, 404, 409 (already liked) |
| DELETE | `/posts/{post_id}/like` | yes | 204, 401, 404 |
| GET | `/posts/{post_id}/likes` | no | 200, 404 |

**AI, consent and payment**

| Method | Path | Login | What it does |
|---|---|---|---|
| PUT | `/posts/{post_id}/ai-permission` | yes, only author | allow or revoke AI use of a story |
| POST | `/me/subscribe` | yes | become a member for 30 days (demo, no real money) |
| GET | `/search?query=...` | yes, only members | passages that best match the question |
| GET | `/me/earnings` | yes | what my stories earned |
| GET | `/me/spending` | yes | where my fee went |
| GET | `/payouts` | yes | payout per author |
| GET | `/stats` | no | totals for the dashboard |
| POST | `/admin/scan-duplicates` | yes | find copied stories |
| GET | `/admin/repetition` | yes | repeated posts for all authors |
| GET | `/users/{user_id}/repetition` | yes | repeated posts for one author |

The `/admin` routes only need a login for now. There is no admin role yet.

### Rules I decided

- Reading posts is public. Writing needs a login. Changing a post needs to be its author.
- The author of a post always comes from the token, never from the request body.
- Emails are saved in lower case, so `Mary@x.com` and `mary@x.com` are the same user.
- Users are never deleted (`RESTRICT`), so their posts stay.

### Postman / Bruno collection

- `postman/Blog Platform Postman.json`: import it in Postman.
- `bruno/`: the same requests for [Bruno](https://www.usebruno.com/).

Log in first, then paste your token into the **Auth** tab (Bearer Token).

## Tests

The integration tests use a **separate database** (`blog_test`), so they never touch
the real data. `tests/conftest.py` sets the test database before the app is loaded,
and empties the tables after every test.

Run all tests:

```bash
uv run pytest -v
```

**Unit tests** (no database, no HTTP):

- `tests/test_unit.py`: password hashing, JWT tokens, only the author can delete
- `tests/test_chunking.py`: splitting stories into passages

**Integration tests** (the whole API with the test database):

- `tests/test_auth.py`: register, login, `/auth/me`
- `tests/test_post.py`: create, read, edit, delete, pagination, permissions
- `tests/test_follow.py`: follow, unfollow, my following list
- `tests/test_like.py`: like, unlike, counting
- `tests/test_ai_permission.py`: only the author decides about AI use
- `tests/test_fairness.py`: members only, consent, fair split of the fee
- `tests/test_duplicates.py`: exact copies, near copies, flagged authors

## Future improvements

- An AI that writes the answer itself and cites the stories it used
- Real payments, and payouts per month
- An admin role
- Comments
- Search in title and body
- Drafts and published posts
- Images and videos for posts (object storage, for example MinIO)
- A list of my followers (`/me/followers`)

## Author

Atiyeh Soleimani, ReDI School Munich, Back-end Development, Autumn 2026