from pydantic import BaseModel


class ScanResult(BaseModel):
    exact_copies: int
    near_copies: int


class RepetitionReport(BaseModel):
    author_id: int
    posts: int
    repeated: int
    ratio: float
    flagged: bool


class AuthorRepetition(RepetitionReport):
    username: str
