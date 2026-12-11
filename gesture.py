"""Landmark-based Rock/Paper/Scissors classifier on top of MediaPipe Hands."""
import threading
import cv2
import numpy as np

FINGERS = {"index": (5, 6, 8), "middle": (9, 10, 12), "ring": (13, 14, 16), "pinky": (17, 18, 20)}
# Which of [index, middle, ring, pinky] are extended for each gesture.
TEMPLATES = {"rock": (0, 0, 0, 0), "paper": (1, 1, 1, 1), "scissors": (1, 1, 0, 0)}
EXT_RATIO = 1.15   # tip-to-wrist / pip-to-wrist distance ratio above which a finger is "extended"
MIN_CONF = 0.6


def finger_scores(lm):
    """Return P(extended) per finger. Uses distances to the wrist, so it is rotation invariant."""
    pts = np.asarray(lm, dtype=float)[:, :2]
    wrist = pts[0]
    out = []
    for _, pip, tip in FINGERS.values():
        ratio = np.linalg.norm(pts[tip] - wrist) / (np.linalg.norm(pts[pip] - wrist) + 1e-6)
        out.append(float(np.clip(0.5 + (ratio - EXT_RATIO) / 0.6, 0, 1)))
    return out


def classify(lm):
    """lm: 21 (x, y[, z]) landmarks. Returns (gesture, confidence, finger_scores)."""
    fs = finger_scores(lm)
    best, best_score = "unclear", 0.0
    for name, t in TEMPLATES.items():
        score = float(np.mean([p if e else 1 - p for p, e in zip(fs, t)]))
        if score > best_score:
            best, best_score = name, score
    if best_score < MIN_CONF:
        best = "unclear"
    return best, round(best_score, 3), [round(p, 3) for p in fs]


class HandDetector:
    def __init__(self):
        import mediapipe as mp
        self._hands = mp.solutions.hands.Hands(
            static_image_mode=False, max_num_hands=1, model_complexity=0,
            min_detection_confidence=0.6, min_tracking_confidence=0.5)
        self._lock = threading.Lock()  # MediaPipe graphs are not thread-safe

    def detect(self, bgr):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        with self._lock:
            res = self._hands.process(rgb)
        if not res.multi_hand_landmarks:
            return {"hand": False, "gesture": "none", "confidence": 0.0, "landmarks": [], "fingers": []}
        lm = [(p.x, p.y, p.z) for p in res.multi_hand_landmarks[0].landmark]
        gesture, conf, fingers = classify(lm)
        return {"hand": True, "gesture": gesture, "confidence": conf,
                "landmarks": [[round(x, 4), round(y, 4)] for x, y, _ in lm], "fingers": fingers}

    def detect_jpeg(self, data):
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode image")
        return self.detect(img)
