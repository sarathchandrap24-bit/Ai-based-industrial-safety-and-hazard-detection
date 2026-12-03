"""
Face detection + recognition using OpenCV's built-in models (YuNet + SFace).
No extra packages needed beyond opencv-python.

- models/face_detection_yunet_2023mar.onnx   finds faces in an image
- models/face_recognition_sface_2021dec.onnx turns a face into 128 numbers
- faces_db.npz                                 built by enroll_faces.py
"""
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DET_MODEL = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")
REC_MODEL = os.path.join(HERE, "models", "face_recognition_sface_2021dec.onnx")
DB_PATH = os.path.join(HERE, "faces_db.npz")

DET_MIN_SCORE = 0.8        # minimum confidence to count something as a face
MATCH_THRESHOLD = 0.363    # SFace cosine threshold recommended by OpenCV


def make_detector(width=320, height=320):
    return cv2.FaceDetectorYN_create(DET_MODEL, "", (width, height), DET_MIN_SCORE, 0.3, 5000)


def make_recognizer():
    return cv2.FaceRecognizerSF_create(REC_MODEL, "")


def load_db():
    if not os.path.exists(DB_PATH):
        return [], []
    data = np.load(DB_PATH)
    return list(data["names"]), list(data["features"])


class FaceMatcher:
    def __init__(self):
        self.detector = make_detector()
        self.recognizer = make_recognizer()
        self.names, self.features = load_db()
        if not self.names:
            print("Face DB is empty - run enroll_faces.py. Everyone will show as Unknown.")
        else:
            print(f"Face DB loaded: {len(set(self.names))} people, {len(self.names)} photos")

    def identify(self, frame):
        """Return the names of the faces found in the frame.
        A face that doesn't match anyone is reported as 'Unknown'.
        Returns [] if no faces are found."""
        h, w = frame.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(frame)
        if faces is None:
            return []

        results = []
        for face in faces:
            aligned = self.recognizer.alignCrop(frame, face)
            feat = self.recognizer.feature(aligned)

            best_name, best_score = "Unknown", 0.0
            for name, db_feat in zip(self.names, self.features):
                db = np.asarray(db_feat, dtype=np.float32).reshape(1, -1)
                score = self.recognizer.match(feat, db, cv2.FaceRecognizerSF_FR_COSINE)
                if score > best_score:
                    best_name, best_score = str(name), score

            if best_score < MATCH_THRESHOLD:
                best_name = "Unknown"
            if best_name not in results:
                results.append(best_name)
        return results
