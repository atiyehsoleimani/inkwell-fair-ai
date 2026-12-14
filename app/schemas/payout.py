from pydantic import BaseModel


class AuthorPayout(BaseModel):
    author_id: int
    username: str
    cents: int


class PostEarning(BaseModel):
    post_id: int
    cents: int


class MyEarnings(BaseModel):
    """Only the signed-in author's own money: never anyone else's."""
    cents: int
    posts: list[PostEarning]


class SpentOn(BaseModel):
    post_id: int
    author_id: int
    username: str
    cents: int


class MySpending(BaseModel):
    """Where the signed-in reader's own fee went: only their own money."""
    fee_cents: int
    posts: list[SpentOn]


class Stats(BaseModel):
    posts: int
    ai_allowed_posts: int
    chunks: int
    repeated_posts: int
    paying_readers: int
    uses: int
    fee_cents: int
    paid_out_cents: int
    authors_paid: int
