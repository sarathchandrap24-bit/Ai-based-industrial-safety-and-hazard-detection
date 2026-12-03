"""
Build the face database from the photos in IOTA/enroll/<Name>/*.jpg

Run once after adding or changing photos:
    python enroll_faces.py
Writes faces_db.npz next to this file.
"""
import os

import cv2
import numpy as np

from face_match import DB_PATH, HERE, make_detector, make_recognizer

ENROLL_DIR = os.path.join(HERE, "enroll")
IMAGE_EXTS = (".jpg", ".jpeg", ".png")


def main():
    if not os.path.isdir(ENROLL_DIR):
        print("Folder not found:", ENROLL_DIR)
        return

    detector = make_detector()
    recognizer = make_recognizer()

    names, features = [], []
    skipped = []

    for person in sorted(os.listdir(ENROLL_DIR)):
        person_dir = os.path.join(ENROLL_DIR, person)
        if not os.path.isdir(person_dir):
            continue

        for filename in sorted(os.listdir(person_dir)):
            if not filename.lower().endswith(IMAGE_EXTS):
                continue
            path = os.path.join(person_dir, filename)

            img = cv2.imread(path)
            if img is None:
                skipped.append((path, "could not open"))
                continue

            h, w = img.shape[:2]
            detector.setInputSize((w, h))
            _, faces = detector.detect(img)
            if faces is None or len(faces) == 0:
                skipped.append((path, "no face found"))
                continue

            # If several faces are in a photo, use the largest one
            face = max(faces, key=lambda f: f[2] * f[3])
            aligned = recognizer.alignCrop(img, face)
            features.append(recognizer.feature(aligned).flatten())
            names.append(person)

    if not names:
        print("No faces enrolled. Check the photos in", ENROLL_DIR)
        return

    np.savez(DB_PATH, names=np.array(names), features=np.array(features, dtype=np.float32))

    print("Enrolled:")
    for person in sorted(set(names)):
        print(f"  {person}: {names.count(person)} photo(s)")
    if skipped:
        print("Skipped:")
        for path, reason in skipped:
            print(f"  {path} - {reason}")
    print("Saved:", DB_PATH)


if __name__ == "__main__":
    main()
