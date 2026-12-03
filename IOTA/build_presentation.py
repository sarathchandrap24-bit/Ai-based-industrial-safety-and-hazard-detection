"""Builds IOTA_Project_Presentation.pptx: 10 slides, cream and gold theme."""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "presentation_images")

CREAM = RGBColor(0xFB, 0xF7, 0xEE)
CARD = RGBColor(0xFF, 0xFD, 0xF7)
GOLD = RGBColor(0xC9, 0xA2, 0x27)
GOLD_LIGHT = RGBColor(0xE8, 0xC8, 0x72)
BROWN = RGBColor(0x3A, 0x2E, 0x1F)
MUTED = RGBColor(0x7A, 0x6A, 0x50)
SERIF = "Georgia"
SANS = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SLIDE_NO = [0]


def add_text(slide, x, y, w, h, text, size=20, bold=False, color=BROWN,
             font=SANS, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
        p.space_after = Pt(7)
    return box


def card(slide, x, y, w, h, title, body, body_size=16):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD
    shape.line.color.rgb = GOLD_LIGHT
    shape.line.width = Pt(1.25)
    shape.shadow.inherit = False
    add_text(slide, x + 0.25, y + 0.18, w - 0.5, 0.6, title, size=19, bold=True, color=GOLD, font=SERIF)
    add_text(slide, x + 0.25, y + 0.8, w - 0.5, h - 0.9, body, size=body_size, color=BROWN)


def new_slide(title, subtitle=None):
    slide = prs.slides.add_slide(BLANK)
    SLIDE_NO[0] += 1
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = CREAM
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = GOLD
    bar.line.fill.background()
    add_text(slide, 0.7, 0.4, 11.9, 0.9, title, size=32, bold=True, color=BROWN, font=SERIF)
    if subtitle:
        add_text(slide, 0.7, 1.1, 11.9, 0.5, subtitle, size=17, color=MUTED)
    line = slide.shapes.add_connector(1, Inches(0.7), Inches(1.65), Inches(12.6), Inches(1.65))
    line.line.color.rgb = GOLD
    line.line.width = Pt(1.5)
    add_text(slide, 11.9, 6.9, 1.2, 0.4, f"{SLIDE_NO[0]:02d}", size=12, color=MUTED, align=PP_ALIGN.RIGHT)
    return slide


def table(slide, x, y, w, rows, col_widths, font_size=15):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.45 * len(rows)))
    tbl = shape.table
    for c, cw in enumerate(col_widths):
        tbl.columns[c].width = Inches(cw)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = GOLD if r == 0 else (CARD if r % 2 else RGBColor(0xF6, 0xEF, 0xDC))
            para = cell.text_frame.paragraphs[0]
            para.runs[0].font.size = Pt(font_size)
            para.runs[0].font.name = SANS
            para.runs[0].font.bold = r == 0
            para.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if r == 0 else BROWN
    return shape


def picture(slide, name, x, y, width=None, height=None):
    kwargs = {}
    if width:
        kwargs["width"] = Inches(width)
    if height:
        kwargs["height"] = Inches(height)
    slide.shapes.add_picture(os.path.join(IMG, name), Inches(x), Inches(y), **kwargs)


# 1. Title
s = prs.slides.add_slide(BLANK)
SLIDE_NO[0] += 1
s.background.fill.solid()
s.background.fill.fore_color.rgb = CREAM
frame = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(0.5), Inches(12.33), Inches(6.5))
frame.fill.background()
frame.line.color.rgb = GOLD
frame.line.width = Pt(2.5)
add_text(s, 0.9, 1.5, 11.5, 0.5, "MINI PROJECT", size=18, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
add_text(s, 0.9, 2.1, 11.5, 1.8, "Industrial Safety Monitoring System", size=50, bold=True, color=BROWN, font=SERIF, align=PP_ALIGN.CENTER)
add_text(s, 0.9, 3.9, 11.5, 0.8, "PPE compliance, gas and temperature monitoring with instant alerts", size=22, color=MUTED, align=PP_ALIGN.CENTER)
add_text(s, 0.9, 5.2, 11.5, 0.9, ["[Team Name]  ·  [College Name]  ·  [Date]"], size=18, color=BROWN, align=PP_ALIGN.CENTER)

# 2. Problem and objectives
s = new_slide("Problem and Objectives")
card(s, 0.7, 2.0, 3.8, 4.6, "The problem",
     ["Workers may work without helmets or vests.", "Gas, smoke or overheating can go unnoticed.", "Manual checks are slow and inconsistent."])
card(s, 4.75, 2.0, 3.8, 4.6, "The goal",
     ["Detect missing PPE from a live camera.", "Monitor gas and temperature continuously.", "Alert people quickly through one dashboard and Telegram."])
card(s, 8.8, 2.0, 3.8, 4.6, "The scope",
     ["One PC with a webcam.", "One NodeMCU with gas and temperature sensors, LED and buzzer.", "Web dashboard and Telegram alerts."])

# 3. Architecture
s = new_slide("System Architecture", "How the parts work together")
boxes = [
    (0.7, "Webcam", "Live video of the work area"),
    (3.6, "PC", "YOLO PPE detection, face recognition, Flask dashboard, Telegram alerts"),
    (7.0, "NodeMCU V3", "Reads DHT11 and MQ-2, drives LED and buzzer"),
    (10.2, "Outputs", "Web dashboard, Telegram messages, LED and buzzer"),
]
for x, title, body in boxes:
    card(s, x, 2.0, 2.7, 3.1, title, body, body_size=15)
for x in (3.45, 6.85, 10.0):
    arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(3.3), Inches(0.35), Inches(0.4))
    arrow.fill.solid()
    arrow.fill.fore_color.rgb = GOLD
    arrow.line.fill.background()
add_text(s, 0.7, 5.5, 11.9, 1.2,
         ["The PC and NodeMCU talk over USB serial (COM5, 115200 baud). The PC sends ALERT or CLEAR. The NodeMCU sends GAS and TEMP readings every 2 seconds.",
          "The dashboard refreshes twice a second and shows video, PPE status, gas, temperature and humidity."],
         size=15, color=MUTED)

# 4. Hardware and software
s = new_slide("Hardware and Software", "What is connected and what each program does")
table(s, 0.7, 1.95, 11.9, [
    ["Component", "NodeMCU connection", "Purpose"],
    ["DHT11 (3-pin module)", "3V3, D2, GND", "Temperature and humidity"],
    ["MQ-2 gas sensor", "VIN, GND, A0", "Gas and smoke level"],
    ["LED (with 220 ohm resistor)", "D5, GND", "Gas and temperature alarm"],
    ["Buzzer", "D6, GND", "Gas and temperature alarm"],
], [4.0, 3.9, 4.0], font_size=15)
card(s, 0.7, 4.25, 5.7, 2.5, "NodeMCU firmware",
     ["Reads sensors every 2 seconds without blocking.", "LED and buzzer only for gas or temperature limits.", "Clears a PPE command if none arrives for 5 seconds."], body_size=15)
card(s, 6.7, 4.25, 5.9, 2.5, "PC software (dashboard.py)",
     ["YOLO detection on every camera frame.", "Sends ALERT or CLEAR, repeated every 3 seconds.", "Reconnects if the USB cable is lost. Marks temperature older than 10 s as stale."], body_size=15)

# 5. Dataset and training
s = new_slide("Dataset and Model Training", "How the PPE model was built and fixed")
card(s, 0.7, 2.0, 5.7, 4.6, "Dataset",
     ["Found that copies of the same photo were spread across train, validation and test. This inflated the first scores.",
      "Grouped every file by its original photo and assigned each group to one split.",
      "Final dataset: 8,725 images across four classes, with no overlap between splits."], body_size=15)
card(s, 6.7, 2.0, 5.9, 4.6, "Training",
     ["First run used batch size 16. It ran out of GPU memory (6 GB) at epoch 2.",
      "Second run used batch size 8, starting from earlier weights.",
      "25 epochs, about 4.8 hours on an RTX 3050.",
      "Final model: best_v3.pt, loaded by the dashboard."], body_size=15)

# 6. Model results
s = new_slide("Model Results", "Measured on the held-out test set")
for i, (num, label) in enumerate([("0.85", "Precision"), ("0.74", "Recall"), ("0.85", "mAP50"), ("0.60", "mAP50-95")]):
    card(s, 0.7 + i * 3.0, 1.95, 2.7, 1.75, label, [num], body_size=34)
table(s, 0.7, 4.0, 11.9, [
    ["Class", "Precision", "Recall", "mAP50"],
    ["helmet", "0.81", "0.75", "0.87"],
    ["no-helmet", "0.85", "0.69", "0.81"],
    ["vest", "0.82", "0.91", "0.93"],
    ["no-vest", "0.92", "0.64", "0.81"],
], [4.0, 2.6, 2.6, 2.7], font_size=15)
add_text(s, 0.7, 6.25, 11.9, 0.6,
         "Precision is high, so alerts are usually correct. Recall is lower, so some violations are missed. No-vest had the fewest examples.",
         size=14, color=MUTED)

# 7. Gas and temperature
s = new_slide("Gas and Temperature Sensing", "Calibration and alarm limits")
card(s, 0.7, 2.0, 3.8, 4.6, "Gas: clean air",
     ["MQ-2 read for 9 minutes in room air.", "Minimum 98, maximum 162, average 124.", "Stable after a 2-minute warm-up."], body_size=15)
card(s, 4.75, 2.0, 3.8, 4.6, "Gas: controlled test",
     ["Safe gas source held near the sensor.", "Reading rose from about 140 to 340 within seconds.", "Peaked at the sensor maximum (1024)."], body_size=15)
card(s, 8.8, 2.0, 3.8, 4.6, "Limits and readings",
     ["Gas limit 300, set in the sketch and the dashboard.", "Temperature 30 to 32 C and humidity 63 to 69 percent in the room.", "Temperature limit 45 C."], body_size=15)

# 8. Face identification and enrolment
s = new_slide("Face Identification and Enrolment", "Names the team member in the PPE alert")
picture(s, "face_identification.png", 0.9, 1.85, width=11.5)
add_text(s, 0.7, 5.1, 11.9, 1.9,
         ["Enrolment: each team member has a folder with about 6 clear photos. enroll_faces.py stores 128 numbers for each face in faces_db.npz.",
          "Matching: a face in the frame is compared with every enrolled photo using cosine similarity. A score of 0.363 or higher counts as a match.",
          "Only enrolled team members are named. Anyone else is reported as Unknown. Two team members are enrolled."],
         size=15, color=BROWN)

# 9. Notification process
s = new_slide("How a Violation Becomes a Notification", "From detection to a message on the phone")
picture(s, "notification_flow.png", 0.7, 1.85, height=5.2)
add_text(s, 5.6, 1.95, 7.0, 4.9,
         ["Trigger: sent once when a violation starts, not on every frame.",
          "Identify: faces in the same frame are matched to the team.",
          "Message: time, violation and who was seen, for example \"PPE violation: no-helmet. Seen: sarath\".",
          "Snapshot: the camera image with boxes is attached.",
          "Recipients: Sarath's violations go to Sarath's chat. Unknown or unmatched people go to the supervisor chat.",
          "Limit: one message per person every 60 seconds.",
          "Sending runs in background threads, so the camera never waits for the network.",
          "Gas and temperature alerts follow the same route when a limit is crossed."],
         size=15, color=BROWN)

# 10. Limitations and conclusion
s = new_slide("Limitations and Conclusion")
card(s, 0.7, 2.0, 5.7, 4.8, "Limitations",
     ["No-vest recall is 0.64, so some violations are missed.", "Only two team members are enrolled.", "Face matching depends on light and camera angle.", "The gas limit is calibrated for this location only.", "Fall detection was not built."], body_size=16)
card(s, 6.7, 2.0, 5.9, 4.8, "Conclusion",
     ["The system detects missing helmets and vests in real time, monitors gas and temperature, and sends alerts to a phone.",
      "Each part was built, measured and tested.",
      "Thank you. Questions?"], body_size=16)

out = os.path.join(HERE, "IOTA_Project_Presentation.pptx")
prs.save(out)
print("saved", out, "slides:", len(prs.slides))
