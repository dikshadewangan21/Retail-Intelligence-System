import json
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.orm import Session

from backend.database import Base
from backend.models.events import BaseEvent

# ─────────────────────────────────────────────────────────────
#  EventTable
#  This is the SQLAlchemy model — it describes exactly one row
#  in the "events" table inside retail.db.
#
#  One class  =  one table.
#  One instance of this class  =  one row in that table.
# ─────────────────────────────────────────────────────────────
class EventTable(Base):
    __tablename__ = "events"   # The actual table name in SQLite

    # ── Primary key ─────────────────────────────────────────
    # String UUID, never empty (nullable=False).
    # Matches event_id in your Pydantic BaseEvent.
    event_id = Column(String, primary_key=True, nullable=False)

    # ── Who + where ─────────────────────────────────────────
    # nullable=False means the DB will reject a row without this.
    visitor_id = Column(String, nullable=False, index=True)
    # index=True on visitor_id speeds up queries like
    # "give me all events for visitor-042".

    store_id   = Column(String, nullable=False, index=True)
    # index=True on store_id speeds up per-store analytics.

    # ── When ────────────────────────────────────────────────
    # Stored as a proper DateTime column so SQLite can sort and
    # filter by time efficiently.
    timestamp  = Column(DateTime, nullable=False)

    # ── What happened ───────────────────────────────────────
    # Stored as a plain string (e.g. "ENTRY", "PURCHASE").
    # The Enum validation happens in Pydantic before data reaches
    # the DB, so we don't need a DB-level Enum type.
    event_type = Column(String, nullable=False, index=True)

    # ── Zone (optional) ─────────────────────────────────────
    # nullable=True because ENTRY and EXIT events have no zone.
    zone_id    = Column(String, nullable=True, index=True)

    # ── Extra data ──────────────────────────────────────────
    # SQLite has no native JSON column, so we serialize the dict
    # to a JSON string before saving, and deserialize on read.
    # Text can store very long strings — safe for large metadata.
    event_metadata = Column(Text, nullable=True)

    # ── Helper: Pydantic  →  SQLAlchemy row ─────────────────
    @classmethod
    def from_pydantic(cls, event: BaseEvent) -> "EventTable":
        """
        Convert any Pydantic event model (EntryEvent, PurchaseEvent,
        etc.) into an EventTable row ready to be saved.

        Usage:
            row = EventTable.from_pydantic(entry_event)
            db.add(row)
            db.commit()
        """
        return cls(
            event_id   = event.event_id,
            visitor_id = event.visitor_id,
            store_id   = event.store_id,
            timestamp  = event.timestamp,
            event_type = event.event_type.value,         # Enum → plain string
            zone_id    = event.zone_id,
            event_metadata   = json.dumps(event.metadata)      # dict → JSON string
                         if event.metadata else None,
        )

    # ── Helper: SQLAlchemy row  →  plain dict ───────────────
    def to_dict(self) -> dict:
        """
        Convert a DB row back into a plain Python dict.
        Useful for returning data from API routes.
        """
        return {
            "event_id"   : self.event_id,
            "visitor_id" : self.visitor_id,
            "store_id"   : self.store_id,
            "timestamp"  : self.timestamp.isoformat(),
            "event_type" : self.event_type,
            "zone_id"    : self.zone_id,
            "metadata": json.loads(self.event_metadata)
            if self.event_metadata else None,
        }