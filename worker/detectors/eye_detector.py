import cv2
import numpy as np
import mediapipe as mp
from typing import Dict, Any, Optional, List, Tuple

class EyeDetector:
    def __init__(self):
        """Initialize MediaPipe Face Mesh for eye landmarks."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Define eye landmarks indices
        # For details on these points, see MediaPipe Face Mesh documentation
        self.LEFT_EYE = [362, 385, 387, 263, 373, 380]  # Upper and lower eye points
        self.RIGHT_EYE = [33, 160, 158, 133, 153, 144]  # Upper and lower eye points
        
        # Threshold for eye aspect ratio to indicate closed eyes
        self.EAR_THRESHOLD = 0.2
        
        # Number of consecutive frames eye must be closed to trigger warning
        self.CLOSED_FRAMES_THRESHOLD = 30  # Adjust based on frame rate
        
        # State tracking
        self.closed_frames_count = 0
        self.last_ear = 1.0

    def calculate_ear(self, eye_points: List[List[float]]) -> float:
        """
        Calculate the eye aspect ratio (EAR) given eye landmark points.
        EAR = (h1 + h2) / (2w), where h1, h2 are vertical distances and w is horizontal distance
        """
        # Vertical distances
        h1 = np.linalg.norm(np.array(eye_points[1]) - np.array(eye_points[5]))
        h2 = np.linalg.norm(np.array(eye_points[2]) - np.array(eye_points[4]))
        
        # Horizontal distance
        w = np.linalg.norm(np.array(eye_points[0]) - np.array(eye_points[3]))
        
        # Calculate EAR
        if w == 0:
            return 0.0
        
        ear = (h1 + h2) / (2.0 * w)
        return ear

    def get_eye_landmarks(self, landmarks: Any, image_shape: Tuple[int, int]) -> Tuple[List[List[float]], List[List[float]]]:
        """Extract left and right eye landmarks from face mesh landmarks."""
        left_eye_points = []
        right_eye_points = []
        
        for idx in self.LEFT_EYE:
            lm = landmarks.landmark[idx]
            x, y = int(lm.x * image_shape[1]), int(lm.y * image_shape[0])
            left_eye_points.append([x, y])
            
        for idx in self.RIGHT_EYE:
            lm = landmarks.landmark[idx]
            x, y = int(lm.x * image_shape[1]), int(lm.y * image_shape[0])
            right_eye_points.append([x, y])
            
        return left_eye_points, right_eye_points

    def check_eyes_closed(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Check if eyes are closed for a prolonged period.
        Returns detection result if eyes are closed, None otherwise.
        """
        try:
            # Convert to RGB for MediaPipe
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(image_rgb)
            
            if not results.multi_face_landmarks:
                self.closed_frames_count = 0
                return None
                
            landmarks = results.multi_face_landmarks[0]
            left_eye, right_eye = self.get_eye_landmarks(landmarks, image.shape[:2])
            
            # Calculate EAR for both eyes
            left_ear = self.calculate_ear(left_eye)
            right_ear = self.calculate_ear(right_eye)
            
            # Average EAR of both eyes
            avg_ear = (left_ear + right_ear) / 2.0
            self.last_ear = avg_ear
            
            # Check if eyes are closed
            if avg_ear < self.EAR_THRESHOLD:
                self.closed_frames_count += 1
                
                if self.closed_frames_count >= self.CLOSED_FRAMES_THRESHOLD:
                    return {
                        "type": "eyes_closed",
                        "severity": "high" if self.closed_frames_count > self.CLOSED_FRAMES_THRESHOLD * 1.5 else "medium",
                        "description": f"Eyes closed for {self.closed_frames_count} frames",
                        "confidence": min(1.0, self.closed_frames_count / self.CLOSED_FRAMES_THRESHOLD),
                        "metadata": {
                            "ear_value": avg_ear,
                            "closed_frames": self.closed_frames_count,
                            "left_ear": left_ear,
                            "right_ear": right_ear
                        }
                    }
            else:
                self.closed_frames_count = 0
                
            return None

        except Exception as e:
            self.closed_frames_count = 0
            return {
                "type": "error",
                "severity": "high",
                "description": f"Error in eye detection: {str(e)}",
                "confidence": 1.0
            }

    def draw_debug(self, image: np.ndarray, detection_result: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """Draw debug visualization on the image."""
        if detection_result and "metadata" in detection_result:
            metadata = detection_result["metadata"]
            height = image.shape[0]
            
            # Draw EAR values
            cv2.putText(image, f"EAR: {metadata['ear_value']:.3f}", 
                       (10, height - 60), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.7, (0, 255, 0), 2)
            
            # Draw closed frames count if eyes are closed
            if detection_result["type"] == "eyes_closed":
                cv2.putText(image, f"Eyes Closed: {metadata['closed_frames']} frames", 
                           (10, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.7, (0, 0, 255), 2)
                
                # Draw warning
                cv2.putText(image, "EYES CLOSED!", 
                           (image.shape[1]//2 - 100, height - 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
        
        return image