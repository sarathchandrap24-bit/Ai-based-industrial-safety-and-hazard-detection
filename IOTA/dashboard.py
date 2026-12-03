import os
import threading
import time

import cv2
import requests
import serial
from flask import Flask, Response, jsonify, render_template, request
from ultralytics import YOLO

from face_match import FaceMatcher

app = Flask(__name__)

# ---- Telegram alerts -------------------------------------------------
# Set these in the terminal BEFORE starting dashboard.py (see README).
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
NOTIFY_COOLDOWN = 60          # seconds between alerts of the same kind
alert_state = {"ppe": False, "gas": False, "temp": False}   # True while a hazard is active
notify_last = {}
notify_lock = threading.Lock()

if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
    print("Telegram alerts DISABLED: set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID")


# Each person's own Telegram chat ID. A person gets their own alerts.
# The supervisor chat (TELEGRAM_CHAT_ID) receives every alert.
PERSON_CHAT_IDS = {
    "sarath": "8000826794",
    "tonny": "7047322237",   # fill in Tonny's chat ID once he has pressed Start on @iot0_bot
}


# People whose violations do NOT send a Telegram message
SILENT_NAMES = set()


def recipients_for(seen):
    """Known person -> only that person's chat.
    Unknown person, nobody seen, or a known person without a chat ID -> supervisor chat."""
    ids = set()
    needs_supervisor = not seen
    for name in seen:
        chat_id = PERSON_CHAT_IDS.get(name.lower(), "")
        if chat_id:
            ids.add(chat_id)
        else:
            needs_supervisor = True
    if needs_supervisor and TELEGRAM_CHAT_ID:
        ids.add(TELEGRAM_CHAT_ID)
    return sorted(i for i in ids if i)


def _telegram_post(text, photo, chat_id):
    base = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
    try:
        if photo:
            requests.post(
                f"{base}/sendPhoto",
                data={"chat_id": chat_id, "caption": text},
                files={"photo": ("alert.jpg", photo, "image/jpeg")},
                timeout=10,
            )
        else:
            requests.post(
                f"{base}/sendMessage",
                data={"chat_id": chat_id, "text": text},
                timeout=10,
            )
    except requests.RequestException as e:
        print("Telegram send failed:", e)


def notify(kind, text, photo=None, chat_ids=None):
    """Send an alert in background threads so the camera loop never waits.
    Each kind is limited to one message per NOTIFY_COOLDOWN seconds."""
    if not TELEGRAM_TOKEN:
        return
    targets = [c for c in (chat_ids or [TELEGRAM_CHAT_ID]) if c]
    if not targets:
        return
    with notify_lock:
        now = time.time()
        if now - notify_last.get(kind, 0) < NOTIFY_COOLDOWN:
            return
        notify_last[kind] = now
    stamp = time.strftime("%H:%M:%S")
    for chat_id in targets:
        threading.Thread(
            target=_telegram_post,
            args=(f"[{stamp}] {text}", photo, chat_id),
            daemon=True,
        ).start()

status = {
    "safety": "SAFE",
    "detections": [],
    "fire": "NOFIRE",
    "temperature": None,
    "humidity": None,
    "gas": None,
    "temp_limit": 45.0,   # must match TEMP_LIMIT in the sketch
    "gas_limit": 300      # must match GAS_LIMIT in the sketch
}

latest_frame = None
frame_lock = threading.Lock()

model = YOLO("best_v3.pt")
face_matcher = FaceMatcher()
DETECT_CONF = 0.3     # lower = catches more violations, more false alarms

SERIAL_PORT = "COM5"
arduino = None
arduino_lock = threading.Lock()
send_state = {"last_send": 0.0, "last_try": 0.0}


def open_arduino():
    global arduino
    try:
        arduino = serial.Serial(SERIAL_PORT, 115200, timeout=1)
        time.sleep(2)
        print("Arduino connected on", SERIAL_PORT)
    except (serial.SerialException, OSError):
        arduino = None


def send_command(cmd):
    """Send a command to the NodeMCU. Returns True if it was written.
    Reconnects if the port was lost, trying at most every 2 seconds."""
    global arduino
    with arduino_lock:
        if arduino is None:
            now = time.time()
            if now - send_state["last_try"] < 2:
                return False
            send_state["last_try"] = now
            open_arduino()
            if arduino is None:
                return False
        try:
            arduino.write(cmd.encode())
            return True
        except (serial.SerialException, OSError):
            print("Serial write failed, will reconnect")
            try:
                arduino.close()
            except Exception:
                pass
            arduino = None
            return False


open_arduino()


def detection_loop():
    global latest_frame

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    last_command = ""

    print("YOLO detection loop starting. Camera opened:", cap.isOpened())

    while True:
        ret, frame = cap.read()

        if not ret:
            print("Camera frame failed")
            time.sleep(0.5)
            continue

        results = model(frame, verbose=False, conf=DETECT_CONF)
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

        # Send on every change, and re-send every 3 s so the NodeMCU
        # stays in sync after a board reset or a missed command.
        now = time.time()
        due = now - send_state["last_send"] >= 3
        if command != last_command or due:
            if send_command(command):
                if command != last_command:
                    print("STATUS:", command.strip())
                last_command = command
                send_state["last_send"] = now

        status["safety"] = "DANGER" if alert else "SAFE"
        status["detections"] = detections

        annotated = result.plot()

        cv2.putText(
            annotated,
            "STATUS: " + ("DANGER" if alert else "SAFE"),
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255) if alert else (0, 255, 0),
            2
        )

        ok, buffer = cv2.imencode(".jpg", annotated)

        if ok:
            with frame_lock:
                latest_frame = buffer.tobytes()

        # PPE alert: notify once when a violation starts, with a snapshot
        if alert and not alert_state["ppe"]:
            violations = sorted({d for d in detections if d.startswith("no-")})
            try:
                seen = face_matcher.identify(frame)
            except Exception as e:
                print("Face matching failed:", e)
                seen = []
            who = ", ".join(seen) if seen else "nobody identified"
            # No message when the only person seen is in SILENT_NAMES
            silenced = bool(seen) and all(n.lower() in SILENT_NAMES for n in seen)
            if not silenced:
                notify(
                    "ppe:" + (",".join(sorted(seen)) or "nobody"),
                    f"PPE violation: {', '.join(violations)}. Seen: {who}",
                    buffer.tobytes() if ok else None,
                    chat_ids=recipients_for(seen),
                )
        alert_state["ppe"] = alert


def serial_reader_loop():
    while True:
        port = arduino
        if port is None:
            time.sleep(1)
            continue

        try:
            line = port.readline().decode(errors="ignore").strip()
        except (serial.SerialException, OSError):
            time.sleep(0.5)
            continue

        if line == "FIRE":
            status["fire"] = "FIRE"
        elif line == "NOFIRE":
            status["fire"] = "NOFIRE"
        elif line.startswith("TEMP:"):
            try:
                fields = dict(part.split(":") for part in line.split(","))
                status["temperature"] = float(fields["TEMP"])
                status["humidity"] = float(fields["HUM"])
                status["temp_time"] = time.time()
                hot = status["temperature"] > status["temp_limit"]
                if hot and not alert_state["temp"]:
                    notify("temp", f"High temperature: {status['temperature']:.1f} C")
                alert_state["temp"] = hot
            except (ValueError, KeyError):
                pass
        elif line.startswith("GAS:"):
            try:
                status["gas"] = int(line.split(":")[1])
                high = status["gas"] > status["gas_limit"]
                if high and not alert_state["gas"]:
                    notify("gas", f"Gas/smoke high: {status['gas']} (limit {status['gas_limit']})")
                alert_state["gas"] = high
            except (ValueError, IndexError):
                pass


def generate_mjpeg():
    while True:
        with frame_lock:
            frame = latest_frame

        if frame is None:
            time.sleep(0.05)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        )

        time.sleep(0.03)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/status")
def get_status():
    data = dict(status)
    t = status.get("temp_time")
    # Seconds since the last valid temperature reading (None = never)
    data["temp_age"] = round(time.time() - t, 1) if t else None
    data["arduino_connected"] = arduino is not None
    return jsonify(data)


@app.route("/update", methods=["POST"])
def update_status():
    data = request.json

    status["safety"] = data.get("safety", "SAFE")
    status["detections"] = data.get("detections", [])
    status["fire"] = data.get("fire", status["fire"])

    return jsonify({"message": "updated"})


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_mjpeg(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


if __name__ == "__main__":
    threading.Thread(target=detection_loop, daemon=True).start()
    threading.Thread(target=serial_reader_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True, use_reloader=False)
