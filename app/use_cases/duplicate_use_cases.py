from app.contracts.chunk_repository import ChunkRepository
from app.contracts.post_repository import PostRepository
from app.duplicates import MIN_MATCH_SHARE, NEAR_DISTANCE, content_hash, is_flagged
from app.schemas.duplicate import AuthorRepetition, RepetitionReport, ScanResult


class DuplicateUseCases:
    def __init__(self, post_repo: PostRepository, chunk_repo: ChunkRepository):
        self.post_repo = post_repo
        self.chunk_repo = chunk_repo

    def scan(self) -> ScanResult:
        """Find every repeated post. Step 1 is text-only and identity-blind."""
        duplicate_of: dict[int, int] = {}
        first_with_hash: dict[str, int] = {}
        exact = near = 0

        for post_id, body in self.post_repo.all_bodies():          # oldest first
            # 1. exact copy: cheap and certain
            h = content_hash(body)
            if h in first_with_hash:
                duplicate_of[post_id] = first_with_hash[h]
                exact += 1
                continue
            first_with_hash[h] = post_id

            # 2. near copy: same meaning, other words (only posts that have chunks = AI-allowed)
            for other_post_id, share in self.chunk_repo.near_duplicates(post_id, NEAR_DISTANCE):
                if share >= MIN_MATCH_SHARE:
                    duplicate_of[post_id] = duplicate_of.get(other_post_id, other_post_id)   # point to the root original
                    near += 1
                    break

        self.post_repo.set_duplicates(duplicate_of)
        return ScanResult(exact_copies=exact, near_copies=near)

    def repetition(self, author_id: int) -> RepetitionReport:
        """Only here, after detection, do we look at who wrote the repeats."""
        total, repeated = self.post_repo.count_repeated(author_id)
        return RepetitionReport(author_id=author_id, posts=total, repeated=repeated,
                                ratio=round(repeated / total, 2) if total else 0.0,
                                flagged=is_flagged(repeated, total))

    def repetition_all(self) -> list[AuthorRepetition]:
        return [AuthorRepetition(author_id=author_id, username=username, posts=total, repeated=repeated,
                                 ratio=round(repeated / total, 2) if total else 0.0,
                                 flagged=is_flagged(repeated, total))
                for author_id, username, total, repeated in self.post_repo.count_repeated_all()]
