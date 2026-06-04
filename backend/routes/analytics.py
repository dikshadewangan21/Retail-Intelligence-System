from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models.event_table import EventTable


# ─────────────────────────────────────────────────────────────
#  ROUTER
#  All routes here are grouped under /analytics in the docs.
# ─────────────────────────────────────────────────────────────
router = APIRouter(prefix="/analytics", tags=["analytics"])


# ─────────────────────────────────────────────────────────────
#  GET /analytics/summary
#
#  Returns a bird's-eye view of store activity:
#  how many unique visitors, entries, exits, and purchases.
# ─────────────────────────────────────────────────────────────
@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):

    # ── Total unique visitors ─────────────────────────────────
    # func.count()            → SQL COUNT()
    # distinct(EventTable.visitor_id) → COUNT(DISTINCT visitor_id)
    # This counts each visitor only once, even if they triggered
    # many events (entry, zone, purchase, exit = still 1 visitor).
    total_visitors = db.query(
        func.count(EventTable.visitor_id.distinct())
    ).scalar()
    # .scalar() → returns a single value (an int) instead of a
    # row object. Perfect when you only need one number.

    # ── Helper: count rows where event_type == given value ────
    # Reused three times below — avoids repeating the same query.
    # db.query(func.count()) → SELECT COUNT(*)
    # .filter(...)           → WHERE event_type = '<value>'
    # .scalar()              → pull out the integer result
    def count_by_type(event_type: str) -> int:
        return db.query(func.count()).filter(
            EventTable.event_type == event_type
        ).scalar()

    entries   = count_by_type("ENTRY")
    exits     = count_by_type("EXIT")
    purchases = count_by_type("PURCHASE")

    return {
        "total_visitors": total_visitors,
        "entries":        entries,
        "exits":          exits,
        "purchases":      purchases,
    }


# ─────────────────────────────────────────────────────────────
#  GET /analytics/zones
#
#  Returns how many ZONE_ENTER events happened per zone.
#  Each key is a zone name; each value is the visit count.
#
#  Example: {"electronics": 20, "grocery": 35, "checkout": 10}
# ─────────────────────────────────────────────────────────────
@router.get("/zones")
def get_zone_activity(db: Session = Depends(get_db)):

    # ── GROUP BY zone_id ──────────────────────────────────────
    # This is the SQL equivalent of:
    #   SELECT zone_id, COUNT(*) FROM events
    #   WHERE event_type = 'ZONE_ENTER'
    #     AND zone_id IS NOT NULL
    #   GROUP BY zone_id
    #
    # .with_entities(...)    → SELECT only these two columns,
    #                          not the full row (faster, leaner)
    # func.count()           → COUNT(*) per group
    # .filter(...)           → WHERE clause — only zone entries,
    #                          skip rows where zone_id is NULL
    # .group_by(zone_id)     → one result row per unique zone
    # .all()                 → return as a list of tuples
    #                          e.g. [("electronics", 20), ...]
    results = (
        db.query(
            EventTable.zone_id,
            func.count().label("visit_count"),
            # .label("visit_count") names this column in the result,
            # so we can access it as row.visit_count below.
        )
        .filter(
            EventTable.event_type == "ZONE_ENTER",
            EventTable.zone_id.isnot(None),
            # isnot(None) → IS NOT NULL in SQL.
            # Guards against NULL zone_ids polluting the results.
        )
        .group_by(EventTable.zone_id)
        .all()
    )

    # ── Build the response dict ───────────────────────────────
    # results is a list of Row objects: [(zone_id, visit_count), ...]
    # We convert it into {zone_id: visit_count} for clean JSON output.
    return {row.zone_id: row.visit_count for row in results}