"""Add articles on software architecture, from the operating system up to web applications,
to the existing users of the database in .env (DATABASE_URL).

    uv run python scripts/seed_articles.py

It goes through the use cases (not raw SQL), so posts are created, chunked, embedded and,
where the author allows it, indexed for the AI. Safe to run twice: a title an author already has is skipped.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal  # noqa: E402
from app.dependencies import get_embedder  # noqa: E402
from app.repository.sqlalchemy_chunk_repository import SqlAlchemyChunkRepository  # noqa: E402
from app.repository.sqlalchemy_post_repository import SqlAlchemyPostRepository  # noqa: E402
from app.repository.sqlalchemy_user_repository import SqlAlchemyUserRepository  # noqa: E402
from app.schemas.post import PostCreate  # noqa: E402
from app.use_cases.indexing_use_cases import IndexingUseCases  # noqa: E402
from app.use_cases.post_use_cases import PostUseCases  # noqa: E402

# (author username, title, body, AI allowed?)
ARTICLES = [
    # ---------- operating systems ----------
    ("mary", "Kernel architecture: monolithic or microkernel?",
     "The kernel is the part of an operating system that runs with full hardware privileges. Its architecture "
     "decides how much code runs in that dangerous mode.\n\n"
     "A monolithic kernel, like Linux, puts the scheduler, memory manager, file systems and device drivers in one "
     "address space. Calls between them are plain function calls, so it is fast, but a bug in any driver can crash "
     "the whole system.\n\n"
     "A microkernel keeps only the essentials inside: address spaces, threads and message passing. Drivers and file "
     "systems run as user-space servers. A crashing driver can be restarted, and the trusted code base is small "
     "enough to verify, as seL4 showed. The price is the cost of messages between servers.\n\n"
     "Most real systems are hybrids. The principle behind the choice is general: keep the privileged core small, "
     "isolate what can fail, and pay for isolation only where it buys real safety.", True),
    ("mary", "Processes, threads and scheduling",
     "A process is a running program with its own address space, open files and security identity. A thread is a "
     "path of execution inside a process; threads of one process share memory, which makes communication cheap "
     "and bugs easy.\n\n"
     "The scheduler decides which thread runs on which CPU core and for how long. Round robin gives every thread a "
     "time slice. Priority scheduling favours important work but can starve the rest. Linux's fair scheduler tracks "
     "how much CPU time each thread received and always runs the one that is furthest behind.\n\n"
     "Design lesson for every layer: separate the mechanism (how to switch between threads) from the policy (which "
     "thread should run next). Policies change with workloads; a clean mechanism lets you change them safely.", True),
    ("mary", "Virtual memory and paging",
     "Virtual memory gives every process the illusion of a large, private, contiguous memory. The hardware memory "
     "management unit translates each virtual address to a physical one using page tables, usually in pages of "
     "4 KB.\n\n"
     "This one idea solves several problems. Processes are isolated, because one process cannot even name another "
     "process's memory. Programs can be larger than physical RAM, because rarely used pages are moved to disk and "
     "loaded again on a page fault. Shared libraries are loaded once and mapped into many processes.\n\n"
     "The cost is translation time, which the translation lookaside buffer caches. The lesson for software design: "
     "a good abstraction (one private address space) hides a complex reality and makes isolation the default "
     "instead of a feature every program must remember.", True),
    ("mary", "File systems and journaling",
     "A file system turns a disk, a long array of blocks, into named files and folders. It must keep its own "
     "metadata consistent: which blocks are free, which belong to which file, and where each folder points.\n\n"
     "The danger is a crash in the middle of an update. Writing a file may change a bitmap, an inode and a folder "
     "entry; if power fails after only one of them, the structure is broken. Old systems repaired this with a slow "
     "full disk check at boot.\n\n"
     "Journaling file systems such as ext4 first write the intended changes to a log, then apply them. After a "
     "crash they replay or discard the log. Copy-on-write systems like ZFS never overwrite live data at all. Both "
     "ideas reappear in databases as write-ahead logging: make a change durable as an intention before you make it "
     "real.", True),

    # ---------- data and distributed systems ----------
    ("ahmad", "Transactions and isolation levels",
     "A database transaction groups several changes so that they behave as one: all of them happen or none does. "
     "The ACID properties name the guarantees: atomicity, consistency, isolation and durability.\n\n"
     "Isolation is the subtle one. When many transactions run at the same time, the database decides what each "
     "one may see of the others. Read committed, the PostgreSQL default, never shows uncommitted data but lets two "
     "reads in one transaction see different values. Repeatable read gives each transaction a stable snapshot. "
     "Serializable makes concurrent transactions behave as if they ran one after another, and aborts those that "
     "cannot.\n\n"
     "Classic bugs such as lost updates come from check-then-act code under a weak level. Two remedies: let a "
     "constraint in the database reject the second write, or use optimistic locking with a version column.", True),
    ("ahmad", "Indexes and the query planner",
     "Without an index, a database finds rows by reading the whole table. A B-tree index keeps keys sorted in a "
     "shallow tree, so a lookup touches only a few pages even in a table of millions of rows.\n\n"
     "Indexes are not free. Every insert and update must also update each index, and indexes take disk space and "
     "memory. Index the columns you filter, join and sort on, and remember the leftmost-prefix rule for composite "
     "indexes: an index on (author_id, created_at) helps queries on author_id alone, but not on created_at "
     "alone.\n\n"
     "The query planner decides, per query, whether to use an index at all, based on table statistics. EXPLAIN "
     "ANALYZE shows its plan and the real timings. Special index types exist for special data: GIN for full-text "
     "search and HNSW for nearest neighbour search on vectors.", True),
    ("ahmad", "Consistency in distributed systems",
     "As soon as data lives on more than one machine, the network can fail between them. The CAP theorem states "
     "the hard choice: during a network partition, a system must give up either consistency, so that every read "
     "sees the latest write, or availability, so that every request gets an answer.\n\n"
     "Banking ledgers usually choose consistency and refuse writes they cannot coordinate. Shopping carts and "
     "social feeds often choose availability and accept eventual consistency, where replicas agree after a "
     "while.\n\n"
     "Practical tools follow from this: consensus algorithms such as Raft for a single source of truth, idempotent "
     "operations so that retries are safe, and unique request ids so that a payment is never booked twice. Design "
     "for failure first; the happy path is the easy part.", True),
    ("ahmad", "Caching and the hard problem of invalidation",
     "A cache keeps a copy of expensive results close to where they are needed: in the CPU, in memory with Redis, "
     "in the browser, or at a content delivery network near the user.\n\n"
     "The famous difficulty is invalidation: knowing when a copy is stale. Time-to-live expiry is simple but "
     "serves old data until it expires. Write-through caching updates the cache together with the database. "
     "Cache-aside lets the application read the cache first and fill it on a miss.\n\n"
     "Rules of thumb: cache data that is read far more often than it is written, never cache per-user secrets in a "
     "shared cache, and measure the hit rate before you trust a cache to save you.", False),

    # ---------- application architecture ----------
    ("reza", "Layered architecture and the dependency rule",
     "A layered architecture splits an application by responsibility: routes speak HTTP, use cases hold the "
     "business rules, repositories talk to the database. Each layer can be understood and tested on its own.\n\n"
     "The important part is the direction of dependencies. Use cases must not import the web framework or the "
     "database driver. They depend on contracts, abstract interfaces such as a PostRepository, and the concrete "
     "SQLAlchemy class implements that contract. A composition root wires the real classes together at start-up.\n\n"
     "This is the dependency inversion principle, and it pays off immediately: unit tests replace the repository "
     "with a mock, and a change of database touches one layer instead of the whole code base. Clean architecture "
     "and hexagonal architecture are stricter versions of the same rule.", True),
    ("reza", "SOLID principles in everyday code",
     "SOLID is a set of five design principles for object-oriented code. Single responsibility: a class should "
     "have one reason to change. Open/closed: extend behaviour by adding code, not by editing code that works. "
     "Liskov substitution: a subclass must keep the promises of its base class. Interface segregation: many small "
     "interfaces are better than one large one. Dependency inversion: depend on abstractions, not on concrete "
     "details.\n\n"
     "In a web back end they become concrete habits. An exception hierarchy lets routes catch whole groups of "
     "errors. Separate schemas for create, read and database rows prevent mass assignment and data leaks. "
     "Injecting dependencies makes every part replaceable in tests.\n\n"
     "Treat the principles as questions to ask during review, not as laws to apply everywhere.", True),
    ("reza", "Designing REST APIs that age well",
     "A good REST API is designed around resources, not around screens. Nouns go in the path, such as "
     "/posts/42, and verbs come from HTTP methods: GET reads, POST creates, PUT replaces, PATCH changes part of a "
     "resource and DELETE removes it.\n\n"
     "Status codes are part of the contract: 201 for created, 204 for success without a body, 401 when the client "
     "is not authenticated, 403 when it is authenticated but not allowed, 404 for a missing resource, 409 for a "
     "conflict and 422 for invalid input. Clients build logic on these codes, so keep them consistent.\n\n"
     "Make operations idempotent where you can, paginate every list, validate input at the edge, and never trust "
     "fields such as author ids or prices from the client. OpenAPI documentation keeps the contract visible.", True),
    ("reza", "Monolith or microservices?",
     "A monolith is one deployable application. It is simple to develop, test and debug, and a function call "
     "never fails because of the network. Many successful products run on a well-structured monolith for "
     "years.\n\n"
     "Microservices split the system into independently deployable services, each owning its own data. Teams can "
     "release and scale them separately, but every call becomes a network call that can be slow or fail, data "
     "consistency needs careful design, and operations become much harder.\n\n"
     "A sensible path is a modular monolith first: clear module boundaries, no shared tables between modules. "
     "Split out a service only when a module really needs independent scaling or release cycles.", False),

    # ---------- web, security, quality ----------
    ("matteo", "Rendering strategies for web front ends",
     "Where HTML is produced shapes the performance and complexity of a web application. With client-side "
     "rendering, the server sends a small page and JavaScript builds the interface in the browser; it feels like "
     "an app after the first load, but the first load is slower and search engines see less.\n\n"
     "Server-side rendering builds the HTML on each request, so content appears quickly and works without "
     "JavaScript. Static site generation builds pages once at deploy time and serves them from a CDN, which is the "
     "fastest option for content that rarely changes.\n\n"
     "Modern frameworks mix the three per page. Whatever you choose, keep state in one clear place, treat the API "
     "as a contract, and measure what users actually experience instead of guessing.", True),
    ("matteo", "Security by design",
     "Security cannot be added at the end; it is a property of the architecture. Three principles carry most of "
     "the weight.\n\n"
     "Least privilege: every component gets only the rights it needs. A web application's database user should "
     "not be a superuser, and a token should expire. Defense in depth: assume one layer will fail, so validate "
     "input at the edge, enforce constraints in the database, and check authorization in the business layer as "
     "well. Secure defaults: new content is private until its owner opts in, and new features are off until they "
     "are reviewed.\n\n"
     "Add the basics everywhere: hash passwords with a slow algorithm such as Argon2, keep secrets out of the "
     "repository, and log security events so that an attack can be reconstructed.", True),
    ("matteo", "The testing pyramid",
     "The testing pyramid describes a healthy mix of automated tests. At the bottom are many fast unit tests that "
     "check one function or class with its dependencies replaced by mocks. In the middle are integration tests "
     "that run real components together, for example the API against a real test database. At the top are a few "
     "end-to-end tests that drive the whole system like a user.\n\n"
     "The shape matters because higher tests are slower and break for more reasons. A good test names the "
     "behaviour it protects, prepares its own data and cleans up after itself, and never runs against production "
     "data: point it at a separate test database and add a safety test that fails if it does not.\n\n"
     "Tests are also documentation: they show the next developer exactly what the system promises.", True),
    ("matteo", "CI/CD and observability",
     "Continuous integration runs the build and the tests on every push, so a broken change is caught within "
     "minutes instead of at release time. Continuous delivery goes further and keeps the main branch always ready "
     "to deploy, often with database migrations applied automatically.\n\n"
     "Once software runs in production, observability tells you what it is doing. Logs record individual events, "
     "metrics show trends such as request rate, error rate and latency, and traces follow one request across "
     "services. Together they answer the question every incident starts with: what changed?\n\n"
     "Small, frequent releases with good monitoring are safer than large, rare ones, because each change is easy "
     "to understand and easy to roll back.", True),
]


def main() -> None:
    session = SessionLocal()
    try:
        users = SqlAlchemyUserRepository(session)
        posts = SqlAlchemyPostRepository(session)
        indexer = IndexingUseCases(chunk_repo=SqlAlchemyChunkRepository(session), embedder=get_embedder())
        use_cases = PostUseCases(repo=posts, user_repo=users, indexer=indexer)

        added = skipped = 0
        for username, title, body, allowed in ARTICLES:
            author = users.get_by_username(username)
            if author is None:
                print(f"  ! user '{username}' not found, skipped: {title}")
                continue
            existing = {p.title for p in posts.get_by_author(author.id, limit=1000, offset=0)}
            if title in existing:
                skipped += 1
                continue
            post = use_cases.add(PostCreate(title=title, body=body), author.id)
            if allowed:
                use_cases.set_ai_permission(post.id, author.id, True)   # chunks + vectors for the AI
            added += 1
            print(f"  + {username:7} {'AI' if allowed else '--'}  {title}")
        print(f"\n{added} articles added, {skipped} already there.")
    finally:
        session.close()


if __name__ == "__main__":
    main()
