from ultralytics import YOLO
import cv2
import serial
import time
import requests

model = YOLO("best.pt")

arduino = serial.Serial("COM5", 115200, timeout=1)
time.sleep(2)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

print("INDUSTRIAL SAFETY SYSTEM")
print("YOLO -> NodeMCU -> Dashboard")
print("Camera:", cap.isOpened())
print("Press Q to stop")

last_command = ""

try:
    while True:
        ret, frame = cap.read()

        if not ret:
            print("Camera frame failed")
            break

        results = model(frame, verbose=False)
        result = results[0]

        alert = False
        detections = []

        for box in result.boxes:
            cls = int(box.cls[0])
            name = model.names[cls]

            detections.append(name)

            if name in ["no-helmet", "no-vest"]:
                alert = True

        command = "ALERT\n" if alert else "CLEAR\n"

        if command != last_command:
            arduino.write(command.encode())

            print("STATUS:", command.strip())
            print("DETECTIONS:", detections)

            last_command = command

        dashboard_data = {
            "safety": "DANGER" if alert else "SAFE",
            "detections": detections
        }

        try:
            requests.post(
                "http://127.0.0.1:5000/update",
                json=dashboard_data,
                timeout=0.2
            )
        except requests.RequestException:
            pass

        annotated = result.plot()

        cv2.putText(
            annotated,
            "STATUS: " + ("UNSAFE" if alert else "SAFE"),
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255) if alert else (0, 255, 0),
            2
        )

        cv2.imshow("Industrial Safety Monitor", annotated)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

except KeyboardInterrupt:
    print("\nStopping...")

finally:
    cap.release()
    arduino.close()
    cv2.destroyAllWindows()