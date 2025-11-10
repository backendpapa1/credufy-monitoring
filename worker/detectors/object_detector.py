import cv2
import numpy as np
from typing import Dict, Any, Optional, List, Tuple

class ObjectDetector:
    def __init__(self):
        """Initialize object detector with parameters for phone/object detection."""
        # Minimum contour area to be considered a potential object (adjust based on image size)
        self.MIN_OBJECT_AREA = 5000  # pixels
        
        # Maximum object area (to filter out too large contours)
        self.MAX_OBJECT_AREA = 50000  # pixels
        
        # Aspect ratio range for phone-like objects (height/width)
        self.MIN_PHONE_ASPECT_RATIO = 1.5  # phones are typically taller than wide
        self.MAX_PHONE_ASPECT_RATIO = 2.5
        
        # Motion detection parameters
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=50,
            varThreshold=16,
            detectShadows=False
        )
        
        # Store previous frame for motion detection
        self.prev_frame = None
        
        # Counter for consecutive detections
        self.detection_counter = 0
        self.DETECTION_THRESHOLD = 5  # number of consecutive detections needed

    def detect_motion(self, frame: np.ndarray) -> np.ndarray:
        """
        Detect motion in the frame using background subtraction.
        Returns a binary mask of motion areas.
        """
        # Apply background subtraction
        fg_mask = self.background_subtractor.apply(frame)
        
        # Apply morphological operations to remove noise
        kernel = np.ones((5, 5), np.uint8)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        
        return fg_mask

    def find_objects(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Find potential objects (like phones) in the frame using contour detection.
        Returns a list of detected objects with their properties.
        """
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Get motion mask
        motion_mask = self.detect_motion(gray)
        
        # Edge detection
        edges = cv2.Canny(blurred, 50, 150)
        
        # Combine motion and edges
        combined_mask = cv2.bitwise_or(motion_mask, edges)
        
        # Find contours
        contours, _ = cv2.findContours(
            combined_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        detected_objects = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Filter by area
            if self.MIN_OBJECT_AREA <= area <= self.MAX_OBJECT_AREA:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = h / w
                
                # Check if object matches phone-like proportions
                is_phone_like = (
                    self.MIN_PHONE_ASPECT_RATIO <= aspect_ratio <= self.MAX_PHONE_ASPECT_RATIO
                )
                
                detected_objects.append({
                    "contour": contour,
                    "area": area,
                    "bbox": (x, y, w, h),
                    "aspect_ratio": aspect_ratio,
                    "is_phone_like": is_phone_like,
                    "confidence": min(1.0, area / self.MIN_OBJECT_AREA)
                })
        
        return detected_objects

    def detect_objects(self, frame: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        Main detection method. Returns detection result if objects are found.
        """
        try:
            objects = self.find_objects(frame)
            phone_like_objects = [obj for obj in objects if obj["is_phone_like"]]
            
            if phone_like_objects:
                self.detection_counter += 1
                
                if self.detection_counter >= self.DETECTION_THRESHOLD:
                    # Sort by confidence/area
                    best_detection = max(phone_like_objects, key=lambda x: x["confidence"])
                    
                    return {
                        "type": "phone_detected",
                        "severity": "high",
                        "description": "Phone-like object detected in frame",
                        "confidence": best_detection["confidence"],
                        "metadata": {
                            "bbox": best_detection["bbox"],
                            "area": best_detection["area"],
                            "aspect_ratio": best_detection["aspect_ratio"],
                            "consecutive_detections": self.detection_counter
                        }
                    }
            else:
                self.detection_counter = max(0, self.detection_counter - 1)
            
            return None

        except Exception as e:
            return {
                "type": "error",
                "severity": "high",
                "description": f"Error in object detection: {str(e)}",
                "confidence": 1.0
            }

    def draw_debug(self, frame: np.ndarray, detection_result: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """Draw debug visualization on the frame."""
        debug_frame = frame.copy()
        
        if detection_result and detection_result["type"] == "phone_detected":
            metadata = detection_result["metadata"]
            x, y, w, h = metadata["bbox"]
            
            # Draw bounding box
            cv2.rectangle(
                debug_frame,
                (x, y),
                (x + w, y + h),
                (0, 0, 255),
                2
            )
            
            # Draw detection info
            cv2.putText(
                debug_frame,
                f"Phone Detected (conf: {detection_result['confidence']:.2f})",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )
            
            # Draw consecutive detections counter
            cv2.putText(
                debug_frame,
                f"Detections: {metadata['consecutive_detections']}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )
        
        return debug_frame