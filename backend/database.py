from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ─────────────────────────────────────────────────────────────
#  DATABASE URL
#  "sqlite:///" means "use a local file as the database".
#  ../data/retail.db  →  the file lives in your data/ folder,
#  one level above backend/.
#  SQLite creates this file automatically if it doesn't exist.
# ─────────────────────────────────────────────────────────────
DATABASE_URL = "sqlite:///./data/retail.db"

# ─────────────────────────────────────────────────────────────
#  ENGINE
#  The engine is the single object that knows HOW to talk to
#  SQLite. All queries go through it.
#
#  connect_args={"check_same_thread": False}
#  → SQLite normally allows only one thread to use a connection.
#    FastAPI uses multiple threads, so we turn this restriction
#    off. Safe to do when SQLAlchemy manages connections for us.
# ─────────────────────────────────────────────────────────────
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


# ─────────────────────────────────────────────────────────────
#  SESSION FACTORY
#  A session is like a temporary workspace for one database
#  operation (e.g. one API request).
#
#  autocommit=False  → don't save automatically; we call
#                      db.commit() ourselves so we control when
#                      data is actually written.
#  autoflush=False   → don't push pending changes to the DB
#                      until we're ready.
# ─────────────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


# ─────────────────────────────────────────────────────────────
#  BASE
#  All SQLAlchemy table models (in models/) will inherit from
#  this Base. It registers them so SQLAlchemy knows which tables
#  to create when we call Base.metadata.create_all(engine).
# ─────────────────────────────────────────────────────────────
Base = declarative_base()


# ─────────────────────────────────────────────────────────────
#  get_db()  — dependency for FastAPI routes
#
#  Usage in a route:
#      def my_route(db: Session = Depends(get_db)): ...
#
#  FastAPI calls get_db() before the route runs.
#  yield db  → hands the session to the route.
#  finally   → closes the session after the route finishes,
#               whether it succeeded or raised an error.
#              "Always clean up" — no connection leaks.
# ─────────────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()