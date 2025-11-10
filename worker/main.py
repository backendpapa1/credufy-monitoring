# monitoring/worker/main.py

import os
import time
import json
import requests
import redis
import logging
import cv2
import numpy as np
import base64
from dotenv import load_dotenv
load_dotenv()

# --- Configuration ---
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))
FRAME_QUEUE = "proctor.frames"
ACTION_QUEUE = "proctor.actions"
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "http://localhost:8001/webhook")  # Set your webhook URL here
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
POLL_INTERVAL = float(os.getenv("WORKER_POLL_INTERVAL", 0.2))  # seconds between polls

# --- Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# --- Redis Connection ---
redis_client = redis.StrictRedis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    password=REDIS_PASSWORD,
    decode_responses=True
)

# --- OpenCV Face Detection Setup ---
CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

def decode_base64_image(base64_str):
    """
    Decodes a base64-encoded image to a numpy array (OpenCV format).
    """
    try:
        img_bytes = base64.b64decode(base64_str)
        img_array = np.frombuffer(img_bytes, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        logging.error(f"Failed to decode base64 image: {e}")
        return None

def run_detection(frame_dict):
    """
    Actual detection logic using OpenCV for face detection.
    Returns a list of detection events.
    """
    detections = []
    frame_data = frame_dict.get("frame_data", "")
    metadata = frame_dict.get("metadata", {})

    img = decode_base64_image(frame_data)
    if img is None:
        detections.append({
            "type": "invalid_frame",
            "severity": "high",
            "description": "Frame could not be decoded."
        })
        return detections

    # Detect faces
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))

    num_faces = len(faces)
    if num_faces == 0:
        detections.append({
            "type": "no_face",
            "severity": "high",
            "description": "No face detected in frame."
        })
    elif num_faces > 1:
        detections.append({
            "type": "multiple_faces",
            "severity": "high",
            "description": f"{num_faces} faces detected in frame."
        })
    # You can add more detection logic here (e.g., looking away, eyes closed, etc.)

    # If no detection, return empty list
    return detections

# --- Webhook Sender ---
def send_to_webhook(payload):
    """
    Sends detection/event payload to the external webhook.
    Retries on failure.
    """
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(WEBHOOK_URL, json=payload, timeout=5)
            if resp.status_code == 200:
                logging.info(f"Webhook sent successfully: {payload}")
                return True
            else:
                logging.warning(f"Webhook failed (status {resp.status_code}): {resp.text}")
        except Exception as e:
            logging.error(f"Webhook error (attempt {attempt}): {e}")
        time.sleep(1)
    logging.error(f"Failed to send payload to webhook after {max_retries} attempts: {payload}")
    return False

# --- Worker Loop ---
def worker_loop():
    logging.info("Worker started. Polling for frames...")
    while True:
        frame_json = redis_client.lpop(FRAME_QUEUE)
        if frame_json:
            try:
                frame_dict = json.loads(frame_json)
                logging.info(f"Processing frame: session={frame_dict.get('session_id')} user={frame_dict.get('user_id')}")
                detections = run_detection(frame_dict)
                if detections:
                    for detection in detections:
                        event_payload = {
                            "session_id": frame_dict.get("session_id"),
                            "user_id": frame_dict.get("user_id"),
                            "timestamp": frame_dict.get("timestamp"),
                            "detection": detection,
                            "metadata": frame_dict.get("metadata", {})
                        }
                        send_to_webhook(event_payload)
                        # Optionally enqueue actions (e.g., warnings) to Redis
                        action = {
                            "session_id": frame_dict.get("session_id"),
                            "user_id": frame_dict.get("user_id"),
                            "timestamp": frame_dict.get("timestamp"),
                            "action": detection["type"],  # e.g., "no_face"
                            "severity": detection["severity"]
                        }
                        redis_client.rpush(ACTION_QUEUE, json.dumps(action))
                else:
                    logging.info("No detections for this frame.")
            except Exception as e:
                logging.error(f"Error processing frame: {e}")
        else:
            time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    worker_loop()
