from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.events import BaseEvent
from backend.models.event_table import EventTable


# ─────────────────────────────────────────────────────────────
#  ROUTER
#  APIRouter is a mini-app for grouping related routes.
#  prefix="/events"  → every route here starts with /events
#                      so we write "/ingest" not "/events/ingest"
#  tags=["events"]   → groups these routes under "events" in
#                      the /docs page — easier to navigate
# ─────────────────────────────────────────────────────────────
router = APIRouter(prefix="/events", tags=["events"])


# ─────────────────────────────────────────────────────────────
#  POST /events/ingest
#
#  Accepts a JSON list of event objects, validates each one
#  through Pydantic automatically, saves them to SQLite, and
#  returns how many were saved.
#
#  @router.post("/ingest")  →  handles POST /events/ingest
# ─────────────────────────────────────────────────────────────
@router.post("/ingest")
def ingest_events(
    events: List[BaseEvent],
    # ↑ FastAPI reads the request body and parses it as a list
    #   of BaseEvent objects. If any field is invalid (wrong type,
    #   missing required field), FastAPI rejects the request with
    #   a 422 error automatically — no manual validation needed.

    db: Session = Depends(get_db),
    # ↑ Depends(get_db) calls get_db() before this function runs.
    #   It opens a fresh DB session, hands it here as `db`, and
    #   closes it after the function returns. You never open or
    #   close sessions manually.
):
    try:
        # ── Convert each Pydantic model to a SQLAlchemy row ──
        # from_pydantic() is the helper we wrote in event_table.py.
        # It maps every Pydantic field to its DB column equivalent.
        rows = [EventTable.from_pydantic(event) for event in events]

        # ── Stage all rows in the session ────────────────────
        # db.add_all() queues every row to be inserted.
        # Nothing is written to the file yet — this is still
        # just an in-memory staging area.
        db.add_all(rows)

        # ── Write to disk ────────────────────────────────────
        # db.commit() flushes everything staged above into the
        # SQLite file in one atomic operation.
        # Atomic = either ALL rows are saved, or NONE are.
        # If one row fails, nothing gets saved — no partial data.
        db.commit()

    except Exception as e:
        # ── Roll back on any error ───────────────────────────
        # If commit() fails (e.g. duplicate event_id, disk full),
        # db.rollback() undoes everything staged in this session.
        # Then we raise a 500 so the caller knows what happened.
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "success": True,
        "events_saved": len(rows),
        # len(rows) is the count of events actually committed.
    }


# ─────────────────────────────────────────────────────────────
#  GET /events
#
#  Fetches every row from the events table and returns them
#  as a list of plain dicts.
#
#  @router.get("/")  →  handles GET /events
#  (prefix="/events" + "/" = "/events")
# ─────────────────────────────────────────────────────────────
@router.get("/")
def get_all_events(
    db: Session = Depends(get_db),
    # ↑ Same session dependency as above — opens a fresh session
    #   just for this request and closes it when done.
):
    # db.query(EventTable)  →  SELECT * FROM events
    # .all()               →  fetch every row as a list
    rows = db.query(EventTable).all()

    # to_dict() converts each SQLAlchemy row into a plain Python
    # dict so FastAPI can serialize it to JSON.
    # It also handles deserializing the metadata JSON string back
    # into a dict — defined in event_table.py.
    return [row.to_dict() for row in rows]