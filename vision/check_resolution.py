import cv2

cap = cv2.VideoCapture("data/store1/CAM_1_zone.mp4")
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print("Width:", width)
print("Height:", height)

cap.release()