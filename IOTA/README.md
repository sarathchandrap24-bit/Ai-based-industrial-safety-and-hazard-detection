# IOTA Industrial Safety System

A real-time PPE compliance and environmental hazard monitoring system.
A PC runs YOLOv8 on a webcam feed to detect worker safety equipment (helmets and safety vests), while a NodeMCU V3 (ESP8266) reads environmental sensors (MQ-2 gas/smoke and DHT11 temperature/humidity) and drives local audio-visual alerts (buzzer and LED). A Flask web dashboard provides a centralized real-time view.

---

## 1. Hardware & Wiring Table

### NodeMCU V3 (ESP8266) Pin Connections

| Component | Component Pin | NodeMCU Pin | NodeMCU GPIO / Note | Power Pin |
|---|---|---|---|---|
| **DHT11** (Temp & Humidity) | DATA | **D2** | GPIO4 | VCC -> **3V3**, GND -> **GND** |
| **MQ-2** (Gas / Smoke) | AO (Analog Out) | **A0** | ADC0 (0-1023) | VCC -> **VIN (5V)**, GND -> **GND** |
| **MQ-2** | DO (Digital Out) | *Not connected* | Unused | — |
| **LED** (Visual Alert) | Anode (+) | **D5** | GPIO14 (via 220Ω resistor) | Cathode (-) -> **GND** |
| **Buzzer** (Audio Alarm) | Positive (+) | **D6** | GPIO12 | Negative (-) -> **GND** |
| **PC Connection** | Micro-USB | **USB Port** | Serial **COM5**, 115200 baud | Power & Serial data |

> [!NOTE]
> - MQ-2 heater coil requires 5V from NodeMCU **VIN** pin (powered via USB).
> - DHT11 operates reliably on **3V3**.
> - Always connect a current-limiting resistor (220Ω) in series with the LED.

---

## 2. Serial Communication Protocol

- **Port / Baud:** `COM5` at `115200` baud.
- **PC -> NodeMCU:**
  - `ALERT\n` : Sent when a PPE violation (`no-helmet` or `no-vest`) is detected.
  - `CLEAR\n` : Sent when all detected personnel are compliant.
- **NodeMCU -> PC** (transmitted every 2 seconds):
  - `GAS:<0-1023>\n` : Raw ADC reading from MQ-2 sensor.
  - `TEMP:<celsius>,HUM:<percent>\n` : Valid temperature and humidity from DHT11.

---

## 3. How to Upload the Arduino Sketch

1. Open the Arduino IDE.
2. Ensure ESP8266 board support is installed:
   - Go to **File -> Preferences -> Additional Boards Manager URLs** and add:
     `http://arduino.esp8266.com/stable/package_esp8266com_index.json`
   - Go to **Tools -> Board -> Boards Manager**, search for `esp8266`, and install it.
3. Install required libraries via **Sketch -> Include Library -> Manage Libraries...**:
   - `DHT sensor library` by Adafruit
   - `Adafruit Unified Sensor`
4. Connect the NodeMCU to your PC via USB.
5. In the Arduino IDE:
   - **Board:** Select `NodeMCU 1.0 (ESP-12E Module)`
   - **Port:** Select `COM5` (or your detected COM port)
   - **Upload Speed:** `115200`
6. Open the sketch:
   `C:\Users\USER\Documents\Arduino\sketch_sep22a\sketch_sep22a.ino`
7. Ensure `dashboard.py`, `safety_system.py`, or any Serial Monitor is **closed** so the COM port is not locked.
8. Click **Upload** and wait for `Leaving... Hard resetting via RTS pin...`.

---

## 4. How to Run the Dashboard

1. Open PowerShell or a terminal and navigate to the project directory:
   ```powershell
   cd C:\Users\USER\Documents\IOTA
   ```
2. Activate the virtual environment:
   ```powershell
   .\venv\Scripts\activate
   ```
3. Verify that `best_v3.pt` is in `C:\Users\USER\Documents\IOTA\`.
   `best.pt` is the older fallback model. `dataset_v2/data_v2.yaml` describes the dataset used for v3.
4. Ensure no other script is using `COM5`. `safety_system.py` is an old standalone script and must not run together with the dashboard.
5. Start the application:
   ```powershell
   python dashboard.py
   ```
6. Open your browser and navigate to:
   [http://localhost:5000](http://localhost:5000) or [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## 5. How to Tune Safety Limits

Both the NodeMCU sketch and `dashboard.py` enforce safety thresholds. **These limits must match across both files** so hardware alarms and dashboard alerts trigger synchronously.

| Parameter | Default Value | Sketch (`sketch_sep22a.ino`) | Dashboard (`dashboard.py`) |
|---|---|---|---|
| **Gas / Smoke Limit** | `300` | `const int GAS_LIMIT = 300;` | `"gas_limit": 300` |
| **Temperature Limit** | `45.0` °C | `const float TEMP_LIMIT = 45.0;` | `"temp_limit": 45.0` |

### MQ-2 calibration

The gas limit of 300 was set from 9 minutes of clean-air readings (98 to 162) and a controlled test that peaked at 1024. With user supervision, warm the sensor for at least two minutes, then record approximately 10 minutes of clean-air readings and note the minimum and maximum. Record the peak from a brief test exposure chosen by the user, away from people and ignition sources, and ventilate afterwards. Select a threshold above the clean-air maximum with margin and below the test peak. If the readings do not leave room for a threshold, investigate before choosing one. Update `GAS_LIMIT` in the sketch and `gas_limit` in the dashboard to the same value.

The temperature limit is 45.0 ?C in both files.

## Telegram alerts

`dashboard.py` sends Telegram messages for:
- PPE violation (with a camera snapshot and the names of recognised people, or "nobody identified")
- Gas above `gas_limit`
- Temperature above `temp_limit`

Each alert type sends at most one message per 60 seconds.

Setup (once):
1. In Telegram, create a bot with @BotFather and copy its token.
2. Send the bot any message, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy the `chat.id` value.
3. Before starting the dashboard, in the same PowerShell window:
   ```
   $env:TELEGRAM_TOKEN="<your token>"
   $env:TELEGRAM_CHAT_ID="<your chat id>"
   python dashboard.py
   ```

Never commit or share the token. If it is exposed, revoke it in @BotFather and create a new one.

## Face recognition (team members only)

`face_match.py` uses OpenCV's YuNet (detection) and SFace (recognition) models in `models/`.

1. Create one folder per person under `enroll/`, for example `enroll/Sarath/`.
2. Put about 5 clear photos of that person in the folder, with one face per photo.
3. Build the database:
   ```
   python enroll_faces.py
   ```
   This writes `faces_db.npz`. Run it again after any change to the photos.

Only enrol people who have agreed to it. Delete `enroll/` and `faces_db.npz` when the project ends. The matching threshold is `MATCH_THRESHOLD` in `face_match.py`; faces below it are reported as "Unknown".

## Detection threshold

`DETECT_CONF` in `dashboard.py` (default 0.3) sets the minimum confidence for a YOLO detection. Lower values catch more violations but raise more false alarms.
