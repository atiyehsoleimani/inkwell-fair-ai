from app.attribution import split_cents
from app.contracts.usage_repository import UsageRepository
from app.schemas.payout import AuthorPayout, MyEarnings, MySpending, PostEarning, SpentOn, Stats

MONTHLY_FEE_CENTS = 1000   # each paid reader pays 10.00 €


class PayoutUseCases:
    def __init__(self, usage_repo: UsageRepository, fee_cents: int = MONTHLY_FEE_CENTS):
        self.usage_repo = usage_repo
        self.fee_cents = fee_cents

    def _cents_per_post(self) -> dict[int, int]:
        """User-centric and identity-blind: each reader's fee is split ONLY among the posts that reader used."""
        per_reader: dict[int, dict[int, float]] = {}
        for reader_id, post_id, share in self.usage_repo.shares_per_reader():
            per_reader.setdefault(reader_id, {})[post_id] = share

        cents_per_post: dict[int, int] = {}
        for shares in per_reader.values():
            for post_id, cents in split_cents(self.fee_cents, shares).items():
                cents_per_post[post_id] = cents_per_post.get(post_id, 0) + cents
        return cents_per_post

    def payouts(self) -> list[AuthorPayout]:
        # 1. split the money per post, without knowing any author
        cents_per_post = self._cents_per_post()

        # 2. only now is identity joined back: post -> author
        authors = self.usage_repo.authors_of(list(cents_per_post))
        per_author: dict[int, AuthorPayout] = {}
        for post_id, cents in cents_per_post.items():
            author_id, username = authors[post_id]
            payout = per_author.setdefault(author_id, AuthorPayout(author_id=author_id, username=username, cents=0))
            payout.cents += cents
        return sorted(per_author.values(), key=lambda p: p.cents, reverse=True)

    def earnings(self, author_id: int) -> MyEarnings:
        """The same split as payouts(), filtered to ONE author's posts after the join."""
        cents_per_post = self._cents_per_post()
        authors = self.usage_repo.authors_of(list(cents_per_post)) if cents_per_post else {}
        mine = [PostEarning(post_id=post_id, cents=cents) for post_id, cents in cents_per_post.items()
                if authors.get(post_id, (None,))[0] == author_id]
        mine.sort(key=lambda p: p.cents, reverse=True)
        return MyEarnings(cents=sum(p.cents for p in mine), posts=mine)

    def spending(self, reader_id: int) -> MySpending:
        """One reader's fee, split exactly like in payouts(): blind split first, names joined after."""
        shares = {post_id: share for reader, post_id, share in self.usage_repo.shares_per_reader() if reader == reader_id}
        if not shares:
            return MySpending(fee_cents=self.fee_cents, posts=[])
        cents_per_post = split_cents(self.fee_cents, shares)
        authors = self.usage_repo.authors_of(list(cents_per_post))
        posts = [SpentOn(post_id=post_id, author_id=authors[post_id][0], username=authors[post_id][1], cents=cents)
                 for post_id, cents in cents_per_post.items()]
        posts.sort(key=lambda p: p.cents, reverse=True)
        return MySpending(fee_cents=self.fee_cents, posts=posts)

    def stats(self) -> Stats:
        payouts = self.payouts()
        return Stats(**self.usage_repo.counts(), fee_cents=self.fee_cents,
                     paid_out_cents=sum(p.cents for p in payouts), authors_paid=len(payouts))
