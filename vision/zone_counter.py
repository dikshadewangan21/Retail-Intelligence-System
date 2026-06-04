from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture("data/store1/CAM_1_zone.mp4")

# RIGHT SIDE ZONE
ZONE_X1 = 1600
ZONE_Y1 = 100

ZONE_X2 = 1920
ZONE_Y2 = 1080

zone_ids = set()
zone_count = 0

while True:

    success, frame = cap.read()

    if not success:
        break

    results = model.track(
        frame,
        persist=True,
        classes=[0],
        verbose=False
    )

    annotated = results[0].plot()

    # Draw Zone
    cv2.rectangle(
        annotated,
        (ZONE_X1, ZONE_Y1),
        (ZONE_X2, ZONE_Y2),
        (0, 255, 255),
        4
    )

    cv2.putText(
        annotated,
        "ZONE",
        (ZONE_X1, ZONE_Y1 - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 255),
        2
    )

    if results[0].boxes.id is not None:

        boxes = results[0].boxes.xyxy.cpu().numpy()
        ids = results[0].boxes.id.cpu().numpy()

        for box, track_id in zip(boxes, ids):

            x1, y1, x2, y2 = box

            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            # Person center point
            cv2.circle(
                annotated,
                (center_x, center_y),
                5,
                (255, 0, 0),
                -1
            )

            # Check if inside zone
            if (
                ZONE_X1 < center_x < ZONE_X2
                and
                ZONE_Y1 < center_y < ZONE_Y2
            ):

                if track_id not in zone_ids:

                    zone_ids.add(track_id)
                    zone_count += 1

                    print(
                        f"ZONE VISIT | ID={int(track_id)} | TOTAL={zone_count}"
                    )

    # Counter Background
    cv2.rectangle(
        annotated,
        (10, 10),
        (420, 90),
        (0, 0, 0),
        -1
    )

    cv2.putText(
        annotated,
        f"Zone Visits: {zone_count}",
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
        "Zone Counter",
        display
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()