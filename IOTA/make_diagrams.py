"""Draws the presentation diagrams (cream and gold style) into presentation_images/."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presentation_images")
os.makedirs(OUT, exist_ok=True)

CREAM = "#FBF7EE"
CARD = "#FFFDF7"
GOLD = "#C9A227"
GOLD_LIGHT = "#E8C872"
BROWN = "#3A2E1F"
MUTED = "#7A6A50"


def box(ax, x, y, w, h, title, sub=None, fc=CARD):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fc, ec=GOLD, lw=2))
    ax.text(x + w / 2, y + h - 0.38 if sub else y + h / 2, title, ha="center", va="center",
            fontsize=11.5, fontweight="bold", color=BROWN, family="serif")
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.25, sub, ha="center", va="center", fontsize=9, color=MUTED)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=18, color=GOLD, lw=2))


def canvas(width, height):
    fig, ax = plt.subplots(figsize=(width, height), dpi=160)
    fig.patch.set_facecolor(CREAM)
    ax.set_facecolor(CREAM)
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, facecolor=CREAM, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("saved", path)


# 1. Face identification pipeline (left to right)
fig, ax = canvas(16.6, 4.6)
steps = [
    ("1 Camera frame", "live webcam image"),
    ("2 Find faces", "YuNet detector\nbox and 5 landmarks"),
    ("3 Align and crop", "straighten the face\nusing the landmarks"),
    ("4 Make a code", "SFace model:\n128 numbers per face"),
    ("5 Compare", "cosine similarity\nwith each enrolled photo"),
    ("6 Decide", "best score >= 0.363\nname, or Unknown"),
]
w, h, gap = 2.3, 2.3, 0.4
x = 0.2
for i, (t, s) in enumerate(steps):
    box(ax, x, 1.1, w, h, t, s)
    if i < len(steps) - 1:
        arrow(ax, x + w + 0.03, 2.25, x + w + gap - 0.03, 2.25)
    x += w + gap
ax.text(8.3, 4.0, "How a face is identified", ha="center", fontsize=18, fontweight="bold", color=BROWN, family="serif")
ax.text(8.3, 0.45, "Only the faces found in the frame are checked. Each face is compared with every enrolled photo.",
        ha="center", fontsize=11, color=MUTED)
save(fig, "face_identification.png")

# 2. Enrolment (folders -> database)
fig, ax = canvas(12, 3.8)
box(ax, 0.3, 1.0, 2.8, 2.0, "enroll\\ folder", "one subfolder per person\nabout 6 photos each")
box(ax, 3.7, 1.0, 2.8, 2.0, "Detect face", "largest face in each photo")
box(ax, 7.1, 1.0, 2.8, 2.0, "Store 128 numbers", "one entry per photo")
box(ax, 10.2, 0.2, 1.7, 1.3, "faces_db.npz", None, fc="#F3E7C4")
arrow(ax, 3.15, 2.0, 3.65, 2.0)
arrow(ax, 6.55, 2.0, 7.05, 2.0)
arrow(ax, 9.95, 1.8, 10.15, 1.2)
ax.text(6, 3.5, "Enrolment: building the face database", ha="center", fontsize=17, fontweight="bold",
        color=BROWN, family="serif")
ax.text(6, 0.3, "Run once after the photos change. Only enrolled team members can be named.",
        ha="center", fontsize=11, color=MUTED)
save(fig, "enrolment.png")

# 3. Notification flow (top to bottom)
fig, ax = canvas(9, 10.6)
flow = [
    ("PPE violation starts", "no-helmet or no-vest seen for the first time"),
    ("Identify faces in the same frame", "names found, or Unknown"),
    ("Build the message", "time, violation, who was seen"),
    ("Attach snapshot", "annotated camera image as JPEG"),
    ("Choose recipients", "supervisor chat + the named person's chat"),
    ("Check 60-second cooldown", "same alert type sent recently? then stop"),
    ("Send in background thread", "Telegram Bot API: sendPhoto"),
    ("Telegram delivers to phone", "message from @iot0_bot"),
]
top = 9.6
for i, (t, s) in enumerate(flow):
    bottom = top - 0.85 - i * 1.15
    box(ax, 1.2, bottom, 6.6, 0.85, t, s)
    if i < len(flow) - 1:
        arrow(ax, 4.5, bottom - 0.02, 4.5, bottom - 0.28)
ax.text(4.5, 10.3, "From violation to phone message", ha="center", fontsize=17, fontweight="bold",
        color=BROWN, family="serif")
save(fig, "notification_flow.png")
