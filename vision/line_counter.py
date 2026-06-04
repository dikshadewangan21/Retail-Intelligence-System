from ultralytics import YOLO
import cv2
import requests

# Load YOLO model
model = YOLO("yolov8n.pt")

# Open video
cap = cv2.VideoCapture("data/store1/CAM_3_entry.mp4")

# Entry line position
LINE_X = 960

counted_ids = set()
entry_count = 0

while True:

    success, frame = cap.read()

    if not success:
        break

    results = model.track(
        frame,
        persist=True,
        classes=[0],   # Detect persons only
        verbose=False
    )

    annotated = results[0].plot()

    h, w = annotated.shape[:2]

    # Draw entry line
    cv2.line(
        annotated,
        (LINE_X, 0),
        (LINE_X, h),
        (0, 0, 255),
        6
    )

    cv2.putText(
        annotated,
        "ENTRY LINE",
        (LINE_X - 130, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        2
    )

    if results[0].boxes.id is not None:

        boxes = results[0].boxes.xyxy.cpu().numpy()
        ids = results[0].boxes.id.cpu().numpy()

        for box, track_id in zip(boxes, ids):

            x1, y1, x2, y2 = box

            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            # Draw center point
            cv2.circle(
                annotated,
                (center_x, center_y),
                5,
                (255, 0, 0),
                -1
            )

            # Count entry when crossing line
            if center_x < LINE_X:

                if track_id not in counted_ids:

                    counted_ids.add(track_id)
                    entry_count += 1

                    print(
                        f"ENTRY DETECTED | ID={int(track_id)} | TOTAL={entry_count}"
                    )

                    # Send event to FastAPI backend
                    event = [{
                        "visitor_id": f"visitor_{int(track_id)}",
                        "store_id": "store_1",
                        "event_type": "ENTRY"
                    }]

                    try:
                        response = requests.post(
                            "http://127.0.0.1:8000/events/ingest",
                            json=event,
                            timeout=5
                        )

                        print(
                            "Backend Response:",
                            response.status_code,
                            response.text
                        )

                    except Exception as e:
                        print("API Error:", e)

    # Counter box
    cv2.rectangle(
        annotated,
        (10, 10),
        (350, 90),
        (0, 0, 0),
        -1
    )

    # Counter text
    cv2.putText(
        annotated,
        f"Entries: {entry_count}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.5,
        (0, 255, 0),
        3
    )

    display = cv2.resize(
        annotated,
        (1280, 720)
    )

    cv2.imshow(
        "Retail Entry Counter",
        display
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()