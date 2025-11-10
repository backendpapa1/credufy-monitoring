#!/usr/bin/env python3

import cv2
import base64
import json
import time
import requests
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def encode_frame(frame):
    """Convert CV2 frame to base64 string."""
    try:
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return base64.b64encode(buffer).decode('utf-8')
    except Exception as e:
        logging.error(f"Failed to encode frame: {e}")
        return None

def main():
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        logging.error("Could not open webcam")
        return

    logging.info("Webcam initialized successfully")

    # API endpoint (FastAPI server)
    API_URL = "http://localhost:8000/frames"
    
    try:
        while True:
            # Capture frame
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read frame")
                break

            # Create payload
            payload = {
                "session_id": "test_session_1",
                "user_id": "test_user_1",
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "frame_data": encode_frame(frame),
                "metadata": {
                    "camera_id": "0",
                    "resolution": f"{frame.shape[1]}x{frame.shape[0]}"
                }
            }

            try:
                # Send frame to API
                response = requests.post(API_URL, json=payload)
                if response.status_code == 200:
                    result = response.json()
                    logging.info(f"Frame sent successfully. Response: {result}")
                    if result.get('detections'):
                        for detection in result.get('detections', []):
                            logging.info(f"Detection: {detection['type']} - {detection['description']}")
                else:
                    logging.error(f"Error sending frame. Status: {response.status_code}, Response: {response.text}")
            except requests.exceptions.RequestException as e:
                logging.error(f"Request error: {e}")

            # Display frame (press 'q' to quit)
            cv2.imshow('Test Frame', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            # Rate limiting (adjust as needed)
            time.sleep(0.1)  # 10 FPS

    except KeyboardInterrupt:
        logging.info("Stopping capture...")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        logging.info("Cleanup complete")

if __name__ == "__main__":
    main()