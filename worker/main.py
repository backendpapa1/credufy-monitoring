# monitoring/worker/main.py

import os
import time
import json
import base64
import requests
import redis
import logging
import cv2
import numpy as np
import base64
from typing import Dict, Any, List
from dotenv import load_dotenv
from detectors import GazeDetector, EyeDetector, ObjectDetector, FaceDetector

# Load environment variables
load_dotenv()

import numpy as np
from dotenv import load_dotenv
load_dotenv()

# --- Configuration ---
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))
FRAME_QUEUE = "proctor.frames"
ACTION_QUEUE = "proctor.actions"
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "http://localhost:8001/webhook")
REDIS_PASSWORD=os.getenv("REDIS_PASSWORD")

# Detection configuration
POLL_INTERVAL = float(os.getenv("WORKER_POLL_INTERVAL", 0.2))
DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"
SAVE_DEBUG_FRAMES = os.getenv("SAVE_DEBUG_FRAMES", "false").lower() == "true"
DEBUG_OUTPUT_DIR = os.getenv("DEBUG_OUTPUT_DIR", "debug_frames")

# Create debug output directory if needed
if SAVE_DEBUG_FRAMES and not os.path.exists(DEBUG_OUTPUT_DIR):
    os.makedirs(DEBUG_OUTPUT_DIR)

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

# --- Detection Setup ---
face_detector = FaceDetector()
gaze_detector = GazeDetector()
eye_detector = EyeDetector()
object_detector = ObjectDetector()

def decode_frame(frame_data: str) -> np.ndarray:
    """Decode base64 frame data to OpenCV format."""
    try:
        img_bytes = base64.b64decode(frame_data)
        img_array = np.frombuffer(img_bytes, dtype=np.uint8)
        frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        return frame
    except Exception as e:
        logging.error(f"Error decoding frame: {e}")
        return None

def process_frame(frame: np.ndarray) -> List[Dict[str, Any]]:
    """Process frame through all detectors and return all detections."""
    detections = []
    logging.info("Running face detection...")
    
    # Check face presence and count
    face_result = face_detector.detect_faces(frame)
    if face_result:
        logging.info(f"Face detection result: {face_result['type']}")
        detections.append(face_result)
        if not face_result.get('should_continue', False):
            logging.info("Stopping further detection due to face detection result")
            return detections
        logging.info("Continuing with other checks despite face detection...")
    else:
        logging.info("Single face detected, continuing with other checks...")
    
    # Single face detected, continue with other checks
    # Check gaze direction
    logging.info("Checking gaze direction...")
    gaze_result = gaze_detector.is_looking_away(frame)
    if gaze_result:
        logging.info(f"Gaze detection: Looking away detected")
        detections.append(gaze_result)
    
    # Check eye closure
    logging.info("Checking eye closure...")
    eye_result = eye_detector.check_eyes_closed(frame)
    if eye_result:
        logging.info(f"Eye detection: Eyes closed detected")
        detections.append(eye_result)
    
    # Check for phones/objects
    logging.info("Checking for phones/objects...")
    object_result = object_detector.detect_objects(frame)
    if object_result:
        logging.info(f"Object detection: {object_result['type']} detected")
        detections.append(object_result)
    
    return detections

def save_debug_frame(frame: np.ndarray, frame_id: str, detections: List[Dict[str, Any]]):
    """Save annotated frame for debugging."""
    debug_frame = frame.copy()

    # Apply debug visualizations from each detector
    if any(d["type"] == "looking_away" for d in detections):
        debug_frame = gaze_detector.draw_debug(debug_frame, next(d for d in detections if d["type"] == "looking_away"))

    if any(d["type"] == "eyes_closed" for d in detections):
        debug_frame = eye_detector.draw_debug(debug_frame, next(d for d in detections if d["type"] == "eyes_closed"))

    if any(d["type"] == "phone_detected" for d in detections):
        debug_frame = object_detector.draw_debug(debug_frame, next(d for d in detections if d["type"] == "phone_detected"))

    # Save frame
    output_path = os.path.join(DEBUG_OUTPUT_DIR, f"frame_{frame_id}.jpg")
    cv2.imwrite(output_path, debug_frame)

# --- Worker Loop ---
def worker_loop():
    logging.info("Worker started. Polling for frames...")
    while True:
        frame_json = redis_client.lpop(FRAME_QUEUE)
        if frame_json:
            try:
                frame_dict = json.loads(frame_json)
                session_id = frame_dict.get("session_id")
                user_id = frame_dict.get("user_id")
                
                detection_failed = False
                detection_failure_message = ""
                
                logging.info(f"Starting frame processing: session={session_id} user={user_id}")

                # Decode frame
                frame_data = frame_dict.get("frame_data")
                logging.info("Attempting to decode frame...")
                frame = decode_frame(frame_data)
                if frame is None:
                    logging.error("Frame decoding failed!")
                    continue
                logging.info(f"Frame decoded successfully. Shape: {frame.shape}")

                # Run detections
                logging.info("Starting detection process...")
                detections = process_frame(frame)
                logging.info(f"Detection complete. Found {len(detections)} detections: {[d['type'] for d in detections]}")

                # Save debug frame if enabled
                if SAVE_DEBUG_FRAMES and detections:
                    save_debug_frame(frame, f"{session_id}_{int(time.time())}", detections)

                # Handle all detections at once
                if detections:
                    # Prepare webhook payload with all detections
                    event_payload = {
                        "session_id": session_id,
                        "user_id": user_id,
                        "timestamp": frame_dict.get("timestamp"),
                        "detections": detections,  # Now sending array of all detections
                        "metadata": frame_dict.get("metadata", {}),
                        "detection_failed": detection_failed,
                        "detection_failure_message": detection_failure_message
                    }

                    # Send all detections to webhook at once
                    send_to_webhook(event_payload)
                    
                    # Enqueue actions for each detection
                    for detection in detections:
                        action = {
                            "session_id": session_id,
                            "user_id": user_id,
                            "timestamp": frame_dict.get("timestamp"),
                            "action": detection["type"],
                            "severity": detection["severity"]
                        }
                        redis_client.rpush(ACTION_QUEUE, json.dumps(action))
                        logging.info(f"Detection: {detection['type']} ({detection['severity']})")
                else:
                    logging.debug("No detections for this frame.")

            except Exception as e:
                error_message = f"Error processing frame: {e}"
                logging.error(error_message)
                event_payload = {
                    "session_id": frame_dict.get("session_id") if frame_dict else None,
                    "user_id": frame_dict.get("user_id") if frame_dict else None,
                    "timestamp": frame_dict.get("timestamp") if frame_dict else None,
                    "detections": [],  # Empty array for failed detection
                    "metadata": frame_dict.get("metadata", {}) if frame_dict else {},
                    "detection_failed": True,
                    "detection_failure_message": error_message
                }
                send_to_webhook(event_payload)

        else:
            time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    worker_loop()
