from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid


# ──────────────────────────────────────────────
#  Allowed event types
# ──────────────────────────────────────────────

class EventType(str, Enum):
    ENTRY       = "ENTRY"        # Visitor walked into the store
    EXIT        = "EXIT"         # Visitor walked out of the store
    ZONE_ENTER  = "ZONE_ENTER"   # Visitor entered a specific zone (e.g. electronics)
    ZONE_EXIT   = "ZONE_EXIT"    # Visitor left a specific zone
    PURCHASE    = "PURCHASE"     # Visitor made a purchase


# ──────────────────────────────────────────────
#  Base event — fields shared by every event
# ──────────────────────────────────────────────

class BaseEvent(BaseModel):
    """
    Every retail event inherits these core fields.
    Think of this as the common receipt that every event carries.
    """

    event_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique ID auto-generated for each event. No two events share this."
    )

    visitor_id: str = Field(
        ...,
        description="ID of the person (or camera-tracked object) who triggered the event."
    )

    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Exact date and time the event happened (UTC). Auto-filled if not provided."
    )

    store_id: str = Field(
        ...,
        description="Which store this event happened in. Useful when you manage multiple locations."
    )

    event_type: EventType = Field(
        ...,
        description="What kind of event this is — one of ENTRY, EXIT, ZONE_ENTER, ZONE_EXIT, PURCHASE."
    )

    zone_id: Optional[str] = Field(
        default=None,
        description="Which zone inside the store (e.g. 'aisle-3', 'checkout'). Not needed for ENTRY/EXIT."
    )

    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="A flexible bag for any extra info (e.g. item bought, camera ID, confidence score)."
    )


# ──────────────────────────────────────────────
#  Specific event models
#  Each one locks event_type to its own value
#  so you can never accidentally send the wrong type.
# ──────────────────────────────────────────────

class EntryEvent(BaseEvent):
    """
    Fired when a visitor walks INTO the store.
    zone_id is not needed here — the visitor just arrived.

    Example metadata: {"camera_id": "cam-entrance-1", "confidence": 0.97}
    """
    event_type: EventType = EventType.ENTRY


class ExitEvent(BaseEvent):
    """
    Fired when a visitor walks OUT of the store.
    Can be used to calculate total dwell time (exit.timestamp - entry.timestamp).

    Example metadata: {"dwell_seconds": 420}
    """
    event_type: EventType = EventType.EXIT


class ZoneEnterEvent(BaseEvent):
    """
    Fired when a visitor steps into a zone (e.g. enters the dairy aisle).
    zone_id is REQUIRED here — you must say which zone they entered.

    Example metadata: {"zone_name": "Dairy Aisle", "camera_id": "cam-aisle-4"}
    """
    event_type: EventType = EventType.ZONE_ENTER
    zone_id: str = Field(
        ...,
        description="Required for zone events. Which zone did the visitor enter?"
    )


class ZoneExitEvent(BaseEvent):
    """
    Fired when a visitor leaves a zone.
    Pair with ZoneEnterEvent to calculate time-in-zone.

    Example metadata: {"time_in_zone_seconds": 60}
    """
    event_type: EventType = EventType.ZONE_EXIT
    zone_id: str = Field(
        ...,
        description="Required for zone events. Which zone did the visitor leave?"
    )


class PurchaseEvent(BaseEvent):
    """
    Fired when a visitor completes a purchase.
    metadata carries the cart/receipt details.

    Example metadata: {"items": ["milk", "bread"], "total_amount": 12.50, "currency": "INR"}
    """
    event_type: EventType = EventType.PURCHASE