import cv2
import mediapipe as mp
import numpy as np
from typing import Dict, Any, Optional, List, Tuple

class FaceDetector:
    def __init__(self):
        """Initialize MediaPipe Face Detection for multiple faces."""
        self.mp_face_detection = mp.solutions.face_detection
        self.face_detection = self.mp_face_detection.FaceDetection(
            model_selection=0,  # 0 for short-range, 1 for long-range
            min_detection_confidence=0.5
        )

        # Threshold for how many consecutive frames without a face before triggering
        self.NO_FACE_THRESHOLD = 10  # Adjust based on frame rate
        self.no_face_counter = 0

    def detect_faces(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Detect faces in the image and return appropriate detection result.
        Returns None if exactly one face is detected (normal case).
        """
        try:
            # Convert to RGB for MediaPipe
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = self.face_detection.process(image_rgb)

            if not results.detections:
                # No face detected
                self.no_face_counter += 1
                if self.no_face_counter >= self.NO_FACE_THRESHOLD:
                    return {
                        "type": "no_face",
                        "severity": "high",
                        "description": f"No face detected for {self.no_face_counter} frames",
                        "confidence": min(1.0, self.no_face_counter / self.NO_FACE_THRESHOLD),
                        "metadata": {
                            "frames_without_face": self.no_face_counter
                        },
                        "should_continue": True  # Allow continuing with other detections
                    }
            else:
                self.no_face_counter = 0  # Reset counter when face is detected
                
                num_faces = len(results.detections)
                if num_faces > 1:
                    # Multiple faces detected
                    return {
                        "type": "multiple_faces",
                        "severity": "high",
                        "description": f"Detected {num_faces} faces in frame",
                        "confidence": 1.0,
                        "metadata": {
                            "face_count": num_faces,
                            "face_locations": [
                                self._get_face_location(detection, image.shape)
                                for detection in results.detections
                            ]
                        },
                        "should_continue": True  # Allow continuing with other detections
                    }

            return None  # Normal case: exactly one face detected

        except Exception as e:
            return {
                "type": "error",
                "severity": "high",
                "description": f"Error in face detection: {str(e)}",
                "confidence": 1.0,
                "should_continue": False  # Stop on error
            }

    def _get_face_location(self, detection, image_shape: Tuple[int, int, int]) -> Dict[str, float]:
        """Convert MediaPipe face detection to normalized coordinates."""
        bbox = detection.location_data.relative_bounding_box
        return {
            "x": bbox.xmin,
            "y": bbox.ymin,
            "width": bbox.width,
            "height": bbox.height
        }

    def draw_debug(self, image: np.ndarray, detection_result: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """Draw debug visualization on the image."""
        if not detection_result:
            return image

        debug_image = image.copy()
        h, w = image.shape[:2]

        if detection_result["type"] == "no_face":
            # Draw warning text for no face
            cv2.putText(
                debug_image,
                f"NO FACE DETECTED ({detection_result['metadata']['frames_without_face']} frames)",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        elif detection_result["type"] == "multiple_faces":
            # Draw bounding boxes for multiple faces
            for location in detection_result["metadata"]["face_locations"]:
                x = int(location["x"] * w)
                y = int(location["y"] * h)
                width = int(location["width"] * w)
                height = int(location["height"] * h)

                cv2.rectangle(
                    debug_image,
                    (x, y),
                    (x + width, y + height),
                    (0, 0, 255),
                    2
                )

            # Draw warning text
            cv2.putText(
                debug_image,
                f"MULTIPLE FACES: {detection_result['metadata']['face_count']}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        return debug_image