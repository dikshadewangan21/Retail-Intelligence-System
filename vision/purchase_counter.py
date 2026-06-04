import cv2
import requests
from ultralytics import YOLO

# ─────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────

VIDEO_PATH = "data/store1/CAM_5_billing.mp4"
STORE_ID   = "store_1"
API_URL    = "http://127.0.0.1:8000/events/ingest"
MODEL_PATH = "yolov8n.pt"

BILLING_ZONE = (150, 250, 700, 900)   # (x1, y1, x2, y2)
PERSON_CLASS = 0                       # COCO class 0 = person

# ── Thresholds ────────────────────────────────────────────────

MIN_PURCHASE_DWELL   = 8
# Minimum seconds a visitor must stay in the billing zone
# before their exit counts as a purchase.

STAFF_MIN_VISITS     = 3
# Minimum number of separate billing zone visits before
# the average-dwell check is applied.

STAFF_MAX_AVG_DWELL  = 5
# If a visitor has >= STAFF_MIN_VISITS visits AND their
# average dwell time is < this many seconds, they are a
# staff candidate. A cashier visits constantly but briefly.


# ─────────────────────────────────────────────────────────────
#  HELPER: is the person's centre point inside the zone?
# ─────────────────────────────────────────────────────────────
def is_in_zone(box, zone):
    px = (box[0] + box[2]) / 2
    py = (box[1] + box[3]) / 2
    zx1, zy1, zx2, zy2 = zone
    return zx1 < px < zx2 and zy1 < py < zy2


# ─────────────────────────────────────────────────────────────
#  HELPER: POST PURCHASE event to FastAPI
# ─────────────────────────────────────────────────────────────
def send_purchase_event(visitor_id: str, store_id: str):
    payload = [{"visitor_id": visitor_id,
                "store_id":   store_id,
                "event_type": "PURCHASE"}]
    try:
        r = requests.post(API_URL, json=payload, timeout=2)
        r.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"  [API ERROR] {e}")


# ─────────────────────────────────────────────────────────────
#  HELPER: should this visitor be flagged as a staff candidate?
#
#  Logic:
#    visits >= STAFF_MIN_VISITS   AND
#    average dwell < STAFF_MAX_AVG_DWELL seconds
#
#  A real customer visits the billing zone once or twice and
#  spends a meaningful amount of time paying. A cashier visits
#  many times (every transaction) but each visit is brief
#  because they're on the other side of the counter.
# ─────────────────────────────────────────────────────────────
def is_staff_candidate(dwell_history: list) -> bool:
    if len(dwell_history) < STAFF_MIN_VISITS:
        return False
    avg_dwell = sum(dwell_history) / len(dwell_history)
    return avg_dwell < STAFF_MAX_AVG_DWELL


# ─────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────
def main():
    model = YOLO(MODEL_PATH)

    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open: {VIDEO_PATH}")
        return

    W   = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H   = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    FPS = cap.get(cv2.CAP_PROP_FPS) or 25.0

    print(f"[INFO] Frame size      : {W} x {H}")
    print(f"[INFO] Video FPS       : {FPS:.1f}")
    print(f"[INFO] Billing zone    : {BILLING_ZONE}")
    print(f"[INFO] Min purchase    : {MIN_PURCHASE_DWELL}s dwell")
    print(f"[INFO] Staff candidate : >= {STAFF_MIN_VISITS} visits "
          f"with avg dwell < {STAFF_MAX_AVG_DWELL}s")
    print("[INFO] Press Q to quit.\n")

    # ── Per-visitor state ─────────────────────────────────────
    #
    # zone_entry_frame  {track_id: int}
    #   Frame number when this person entered the billing zone.
    #   Set on entry, cleared on exit.
    #
    # in_billing_zone   {track_id: bool}
    #   Were they inside the zone last frame?
    #   Used to detect entry and exit transitions exactly once.
    #
    # dwell_history     {track_id: [float, float, ...]}
    #   List of completed dwell times (seconds) per visit.
    #   Each exit appends one value. Used to compute avg dwell
    #   for staff candidate detection.
    #
    # staff_candidates  set of track_ids
    #   Once flagged, never generates a PURCHASE event.
    #   Checked and updated on every zone exit.
    #
    # purchased_ids     set of track_ids
    #   Already sent a PURCHASE event — never double-count.

    zone_entry_frame = {}
    in_billing_zone  = {}
    dwell_history    = {}
    staff_candidates = set()
    purchased_ids    = set()

    purchase_total   = 0
    staff_total      = 0
    frame_number     = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[INFO] Video ended.")
            break

        frame_number += 1

        # ── YOLOv8 tracking ──────────────────────────────────
        # persist=True  → stable IDs across frames
        # classes=[0]   → persons only
        # verbose=False → no console spam
        results = model.track(
            frame,
            persist=True,
            classes=[PERSON_CLASS],
            verbose=False,
        )

        if results[0].boxes is not None:
            for box in results[0].boxes:

                if box.id is None:
                    continue

                track_id         = int(box.id[0])
                coords           = box.xyxy[0].tolist()
                visitor_id       = f"visitor_{track_id}"
                currently_inside = is_in_zone(coords, BILLING_ZONE)
                was_inside       = in_billing_zone.get(track_id, False)

                # Initialise dwell history for new track IDs
                if track_id not in dwell_history:
                    dwell_history[track_id] = []

                # ── ZONE ENTRY ───────────────────────────────
                # Transition: outside → inside
                # Record the entry frame so we can measure dwell.
                if currently_inside and not was_inside:
                    in_billing_zone[track_id]  = True
                    zone_entry_frame[track_id] = frame_number

                # ── ZONE EXIT ────────────────────────────────
                # Transition: inside → outside
                # Calculate dwell, update staff check, gate purchase.
                elif not currently_inside and was_inside:
                    in_billing_zone[track_id] = False

                    # ── Calculate dwell time for this visit ──
                    entry_frame = zone_entry_frame.get(track_id, frame_number)
                    dwell_secs  = (frame_number - entry_frame) / FPS
                    # Append to history BEFORE the staff check so
                    # this visit's dwell contributes to the average.
                    dwell_history[track_id].append(dwell_secs)

                    # ── Staff candidate check ─────────────────
                    # Re-evaluate on every exit using full history.
                    # Once flagged, the ID stays flagged permanently.
                    if track_id not in staff_candidates:
                        if is_staff_candidate(dwell_history[track_id]):
                            staff_candidates.add(track_id)
                            staff_total += 1
                            visits  = len(dwell_history[track_id])
                            avg_d   = sum(dwell_history[track_id]) / visits
                            print(
                                f"  STAFF    | ID={track_id:>3} | "
                                f"visits={visits} | avg_dwell={avg_d:.1f}s"
                            )

                    # ── Purchase gate ─────────────────────────
                    if (
                        track_id not in staff_candidates   # not staff
                        and track_id not in purchased_ids  # not already counted
                        and dwell_secs >= MIN_PURCHASE_DWELL  # stayed long enough
                    ):
                        purchased_ids.add(track_id)
                        purchase_total += 1
                        print(
                            f"PURCHASE | ID={track_id:>3} | "
                            f"dwell={dwell_secs:.1f}s | "
                            f"TOTAL={purchase_total}"
                        )
                        send_purchase_event(visitor_id, STORE_ID)

                    elif (
                        track_id not in staff_candidates
                        and track_id not in purchased_ids
                        and dwell_secs < MIN_PURCHASE_DWELL
                    ):
                        # Left too quickly — log for debugging
                        print(
                            f"  SKIP     | ID={track_id:>3} | "
                            f"dwell={dwell_secs:.1f}s "
                            f"(< {MIN_PURCHASE_DWELL}s)"
                        )

                # ── Draw bounding box ─────────────────────────
                x1, y1, x2, y2 = map(int, coords)

                if track_id in staff_candidates:
                    color = (0, 165, 255)            # orange = staff candidate
                    label = f"ID:{track_id} STAFF"
                elif currently_inside:
                    color = (0, 255, 255)             # yellow = inside zone
                    label = f"ID:{track_id}"
                else:
                    color = (0, 255, 0)               # green  = normal visitor
                    label = f"ID:{track_id}"

                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(
                    frame, label, (x1, y1 - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2,
                )

                # ── Live dwell timer (shown below feet) ───────
                # Only for non-staff visitors currently inside.
                if currently_inside and track_id not in staff_candidates:
                    entry_frame = zone_entry_frame.get(track_id, frame_number)
                    elapsed     = (frame_number - entry_frame) / FPS
                    cv2.putText(
                        frame, f"{elapsed:.0f}s", (x1, y2 + 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2,
                    )

        # ── Draw billing zone rectangle ───────────────────────
        zx1, zy1, zx2, zy2 = BILLING_ZONE
        cv2.rectangle(frame, (zx1, zy1), (zx2, zy2), (255, 100, 0), 2)
        cv2.putText(
            frame, "BILLING ZONE", (zx1, zy1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 100, 0), 2,
        )

        # ── HUD overlay ──────────────────────────────────────
        cv2.rectangle(frame, (10, 10), (340, 90), (0, 0, 0), -1)
        cv2.putText(
            frame, f"Purchases      : {purchase_total}",
            (18, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 200), 2,
        )
        cv2.putText(
            frame, f"Staff Candidates: {staff_total}",
            (18, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 165, 255), 2,
        )

        cv2.imshow("Purchase Detection — CAM_5_billing", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("[INFO] Quit by user.")
            break

    cap.release()
    cv2.destroyAllWindows()
    print(
        f"\n[DONE] Purchases: {purchase_total} | "
        f"Staff Candidates: {staff_total}"
    )


if __name__ == "__main__":
    main()