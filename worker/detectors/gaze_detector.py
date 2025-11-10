import cv2
import mediapipe as mp
import numpy as np
from typing import Tuple, Dict, Any, Optional

class GazeDetector:
    def __init__(self):
        """Initialize MediaPipe Face Mesh."""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Indices for the landmarks we care about
        self.LEFT_EYE = [362, 385, 387, 263, 373, 380]
        self.RIGHT_EYE = [33, 160, 158, 133, 153, 144]
        self.FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103,67, 109]

        # Thresholds for head pose angles (in degrees)
        self.YAW_THRESHOLD = 30    # Left/Right rotation
        self.PITCH_THRESHOLD = 20  # Up/Down rotation
        self.ROLL_THRESHOLD = 20   # Head tilt

    def get_face_landmarks(self, image: np.ndarray) -> Optional[Any]:
        """Process the image and return face landmarks if detected."""
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(image_rgb)
        return results.multi_face_landmarks[0] if results.multi_face_landmarks else None

    def calculate_head_pose(self, landmarks: Any, image_shape: Tuple[int, int]) -> Tuple[float, float, float]:
        """
        Calculate head pose angles from landmarks.
        Returns: (pitch, yaw, roll) angles in degrees
        """
        # Convert landmarks to numpy array
        face_2d = []
        face_3d = []
        
        for idx in self.FACE_OVAL:
            lm = landmarks.landmark[idx]
            x, y = int(lm.x * image_shape[1]), int(lm.y * image_shape[0])
            face_2d.append([x, y])
            face_3d.append([x, y, lm.z])

        face_2d = np.array(face_2d, dtype=np.float64)
        face_3d = np.array(face_3d, dtype=np.float64)

        # Camera matrix
        focal_length = image_shape[1]
        center = (image_shape[1]/2, image_shape[0]/2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

        # Distortion coefficients
        dist_matrix = np.zeros((4, 1), dtype=np.float64)

        # Solve PnP
        success, rot_vec, trans_vec = cv2.solvePnP(
            face_3d, face_2d, camera_matrix, dist_matrix, flags=cv2.SOLVEPNP_ITERATIVE
        )

        # Get rotational matrix
        rmat, _ = cv2.Rodrigues(rot_vec)

        # Get angles
        angles = self._rotation_matrix_to_angles(rmat)
        return angles

    def _rotation_matrix_to_angles(self, rotation_matrix: np.ndarray) -> Tuple[float, float, float]:
        """Convert rotation matrix to Euler angles (pitch, yaw, roll) in degrees."""
        pitch = np.arctan2(rotation_matrix[2][1], rotation_matrix[2][2])
        yaw = np.arctan2(-rotation_matrix[2][0], np.sqrt(rotation_matrix[2][1]**2 + rotation_matrix[2][2]**2))
        roll = np.arctan2(rotation_matrix[1][0], rotation_matrix[0][0])
        
        # Convert to degrees
        return (
            np.degrees(pitch),
            np.degrees(yaw),
            np.degrees(roll)
        )

    def is_looking_away(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Determine if the person is looking away based on head pose.
        Returns a dictionary with detection results.
        """
        try:
            landmarks = self.get_face_landmarks(image)
            if landmarks is None:
                return {
                    "type": "looking_away",
                    "severity": "high",
                    "description": "No face landmarks detected",
                    "confidence": 1.0
                }

            pitch, yaw, roll = self.calculate_head_pose(landmarks, image.shape[:2])
            
            # Check if any angle exceeds its threshold
            looking_away = (
                abs(yaw) > self.YAW_THRESHOLD or
                abs(pitch) > self.PITCH_THRESHOLD or
                abs(roll) > self.ROLL_THRESHOLD
            )

            if looking_away:
                # Calculate how severely they're looking away
                max_deviation = max(
                    abs(yaw) / self.YAW_THRESHOLD,
                    abs(pitch) / self.PITCH_THRESHOLD,
                    abs(roll) / self.ROLL_THRESHOLD
                )
                
                return {
                    "type": "looking_away",
                    "severity": "high" if max_deviation > 1.5 else "medium",
                    "description": f"Head pose deviation detected (yaw={yaw:.1f}°, pitch={pitch:.1f}°, roll={roll:.1f}°)",
                    "confidence": min(max_deviation, 1.0),
                    "metadata": {
                        "yaw": yaw,
                        "pitch": pitch,
                        "roll": roll
                    }
                }
            
            return None  # No looking away detected

        except Exception as e:
            return {
                "type": "error",
                "severity": "high",
                "description": f"Error in gaze detection: {str(e)}",
                "confidence": 1.0
            }

    def draw_debug(self, image: np.ndarray, detection_result: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """
        Draw debug visualization on the image.
        Returns the annotated image.
        """
        if detection_result and "metadata" in detection_result:
            angles = detection_result["metadata"]
            height, width = image.shape[:2]
            
            # Draw angles text
            cv2.putText(image, f"Yaw: {angles['yaw']:.1f}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(image, f"Pitch: {angles['pitch']:.1f}", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(image, f"Roll: {angles['roll']:.1f}", 
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Draw looking away warning if detected
            if detection_result["type"] == "looking_away":
                cv2.putText(image, "LOOKING AWAY!", 
                           (width//2 - 100, height - 50),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
        
        return image