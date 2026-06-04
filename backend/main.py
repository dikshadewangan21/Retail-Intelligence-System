from fastapi import FastAPI
from backend.database import engine, Base
import backend.models.event_table  # noqa: F401
from backend.routes.events import router as events_router
from backend.routes.analytics import router as analytics_router


# ─────────────────────────────────────────────────────────────
#  WHY import event_table here?
#
#  SQLAlchemy's Base only knows about a table AFTER the file
#  that defines it has been imported at least once.
#  Importing event_table here "registers" EventTable with Base
#  so the next line (create_all) can see it and create the table.
#
#  noqa: F401 → tells the linter "yes, I know I'm not using
#  this import directly — it's intentional."
# ─────────────────────────────────────────────────────────────


# ─────────────────────────────────────────────────────────────
#  CREATE TABLES
#  Reads every class registered with Base and creates its table
#  in the SQLite file if the table doesn't already exist.
#
#  Safe to run on every startup — it uses CREATE TABLE IF NOT
#  EXISTS under the hood, so existing data is never touched.
# ─────────────────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)


# ─────────────────────────────────────────────────────────────
#  FASTAPI APP
#  This is the main application object.
#  title, description, version appear in the auto-generated
#  docs at  http://localhost:8000/docs
# ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Retail Intelligence API",
    description="Tracks visitor events, zone activity, and purchases.",
    version="1.0.0",
)
app.include_router(events_router)
app.include_router(analytics_router)


# ─────────────────────────────────────────────────────────────
#  GET /health
#
#  A health check endpoint — the simplest possible route.
#  Returns {"status": "ok"} when the server is running.
#
#  Used by:
#    - Docker to verify the container is alive
#    - Your Streamlit frontend to check if the backend is up
#    - Teammates to quickly confirm the server started correctly
#
#  @app.get("/health")  →  respond to HTTP GET requests at /health
# ─────────────────────────────────────────────────────────────
@app.get("/health")
def health_check():
    return {"status": "ok"}