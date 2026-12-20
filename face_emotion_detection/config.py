import cv2
import os


# --- Camera ---
CAMERA_INDEX = 0          # 0 = default webcam, change if you have multiple cameras
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# --- Face Detection (OpenCV Haar Cascade) ---
HAAR_CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
FACE_SCALE_FACTOR = 1.1
FACE_MIN_NEIGHBORS = 5
FACE_MIN_SIZE = (60, 60)

# --- DeepFace ---
DEEPFACE_MODEL = "Emotion"      # DeepFace built-in emotion model
DEEPFACE_DETECTOR_BACKEND = "opencv"  # or "mtcnn", "retinaface", etc.

# --- Cooldown (seconds between emotion analyses to avoid spamming) ---
ANALYZE_COOLDOWN = 2.0

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOGS_DIR, "emotion_log.csv")

# --- UI Colors (BGR format for OpenCV) ---
COLOR_GREEN = (0, 255, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_RED = (0, 0, 255)
FONT = cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE = 0.7
FONT_THICKNESS = 2

# --- Emotion labels (DeepFace returns these 7) ---
EMOTIONS = ["angry", "disgust", "fear", "happy", "sad", "surprise", "neutral"]