from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture("data/store1/CAM_3_entry.mp4")

while True:
    success, frame = cap.read()

    if not success:
        break

    results = model(frame)

    person_count = 0

    for box in results[0].boxes:
        cls = int(box.cls[0])

        if cls == 0:  # person class
            person_count += 1

    annotated_frame = results[0].plot()

    cv2.putText(
        annotated_frame,
        f"Persons: {person_count}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2,
    )

    cv2.imshow("Retail Detection", annotated_frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()