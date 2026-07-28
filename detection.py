"""
Detection module for PostureFocus
Handles person detection, pose estimation, and phone detection using YOLOv8
"""

import cv2
import numpy as np
from ultralytics import YOLO
from typing import Optional, Dict, List, Tuple
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PoseDetector:
    """Handles pose detection and keypoint extraction using YOLOv8-pose"""
    
    # Pose keypoint indices (COCO format)
    KEYPOINT_NAMES = {
        0: 'nose',
        1: 'left_eye',
        2: 'right_eye',
        3: 'left_ear',
        4: 'right_ear',
        5: 'left_shoulder',
        6: 'right_shoulder',
        7: 'left_elbow',
        8: 'right_elbow',
        9: 'left_wrist',
        10: 'right_wrist',
        11: 'left_hip',
        12: 'right_hip',
        13: 'left_knee',
        14: 'right_knee',
        15: 'left_ankle',
        16: 'right_ankle'
    }
    
    def __init__(self, model_path: str = 'yolov8n-pose.pt', 
                 confidence_threshold: float = 0.5):
        """
        Initialize pose detector
        
        Args:
            model_path: Path to YOLOv8-pose model
            confidence_threshold: Minimum confidence for detections
        """
        self.confidence_threshold = confidence_threshold
        
        try:
            self.model = YOLO(model_path)
            logger.info(f"Loaded pose model: {model_path}")
        except Exception as e:
            logger.error(f"Failed to load pose model: {e}")
            raise
    
    def detect(self, frame: np.ndarray) -> Optional[Dict]:
        """
        Detect person and extract pose keypoints
        
        Args:
            frame: Input image frame
            
        Returns:
            Dictionary containing detection results or None
        """
        try:
            results = self.model(frame, verbose=False)
            
            if not results or len(results) == 0:
                return None
            
            result = results[0]
            
            # Get the first person detected (highest confidence)
            if result.keypoints is None or len(result.keypoints) == 0:
                return None
            
            keypoints_data = result.keypoints[0]  # First detection
            
            # Extract keypoints (x, y, confidence)
            if keypoints_data.conf is None:
                return None
            
            confidence = float(keypoints_data.conf.cpu().numpy().mean())
            
            if confidence < self.confidence_threshold:
                return None
            
            # Get keypoint coordinates
            kpts = keypoints_data.xy.cpu().numpy()[0]  # Shape: (17, 2)
            kpts_conf = keypoints_data.conf.cpu().numpy()[0]  # Shape: (17,)
            
            # Build keypoints dictionary
            keypoints = {}
            for idx in range(len(kpts)):
                if idx < len(self.KEYPOINT_NAMES):
                    name = self.KEYPOINT_NAMES[idx]
                    x, y = kpts[idx]
                    conf = float(kpts_conf[idx])
                    keypoints[name] = {
                        'x': float(x),
                        'y': float(y),
                        'confidence': conf,
                        'visible': conf > 0.5
                    }
            
            return {
                'detected': True,
                'confidence': confidence,
                'keypoints': keypoints,
                'bbox': result.boxes[0].xyxy.cpu().numpy()[0].tolist() if len(result.boxes) > 0 else None
            }
        
        except Exception as e:
            logger.error(f"Error in pose detection: {e}")
            return None
    
    def draw_pose(self, frame: np.ndarray, detection: Dict) -> np.ndarray:
        """
        Draw pose keypoints and skeleton on frame
        
        Args:
            frame: Input image
            detection: Detection result from detect()
            
        Returns:
            Frame with pose visualization
        """
        if not detection or not detection['detected']:
            return frame
        
        output = frame.copy()
        keypoints = detection['keypoints']
        
        # Define skeleton connections
        skeleton = [
            ('left_shoulder', 'right_shoulder'),
            ('left_shoulder', 'left_elbow'),
            ('right_shoulder', 'right_elbow'),
            ('left_elbow', 'left_wrist'),
            ('right_elbow', 'right_wrist'),
            ('left_shoulder', 'left_hip'),
            ('right_shoulder', 'right_hip'),
            ('left_hip', 'right_hip'),
            ('nose', 'left_eye'),
            ('nose', 'right_eye'),
            ('left_eye', 'left_ear'),
            ('right_eye', 'right_ear'),
        ]
        
        # Draw skeleton lines
        for pt1_name, pt2_name in skeleton:
            if pt1_name in keypoints and pt2_name in keypoints:
                pt1 = keypoints[pt1_name]
                pt2 = keypoints[pt2_name]
                
                if pt1['visible'] and pt2['visible']:
                    cv2.line(output,
                           (int(pt1['x']), int(pt1['y'])),
                           (int(pt2['x']), int(pt2['y'])),
                           (0, 255, 0), 2)
        
        # Draw keypoints
        for name, kp in keypoints.items():
            if kp['visible']:
                cv2.circle(output, (int(kp['x']), int(kp['y'])), 
                          5, (0, 0, 255), -1)
        
        return output


class ObjectDetector:
    """Handles object detection (e.g., phone) using YOLOv8"""
    
    # COCO class names
    COCO_CLASSES = {
        67: 'cell phone'
    }
    
    def __init__(self, model_path: str = 'yolov8n.pt',
                 confidence_threshold: float = 0.6):
        """
        Initialize object detector
        
        Args:
            model_path: Path to YOLOv8 model
            confidence_threshold: Minimum confidence for detections
        """
        self.confidence_threshold = confidence_threshold
        
        try:
            self.model = YOLO(model_path)
            logger.info(f"Loaded object detection model: {model_path}")
        except Exception as e:
            logger.error(f"Failed to load object model: {e}")
            raise
    
    def detect_phone(self, frame: np.ndarray) -> bool:
        """
        Detect if a phone is present in the frame
        
        Args:
            frame: Input image frame
            
        Returns:
            True if phone detected with sufficient confidence
        """
        try:
            results = self.model(frame, verbose=False)
            
            if not results or len(results) == 0:
                return False
            
            result = results[0]
            
            if result.boxes is None or len(result.boxes) == 0:
                return False
            
            # Check for phone (class 67 in COCO)
            for box in result.boxes:
                class_id = int(box.cls.cpu().numpy()[0])
                confidence = float(box.conf.cpu().numpy()[0])
                
                if class_id == 67 and confidence >= self.confidence_threshold:
                    return True
            
            return False
        
        except Exception as e:
            logger.error(f"Error in phone detection: {e}")
            return False
    
    def get_detections(self, frame: np.ndarray,
                      target_classes: List[int] = None) -> List[Dict]:
        """
        Get all object detections in frame
        
        Args:
            frame: Input image
            target_classes: List of class IDs to detect (None for all)
            
        Returns:
            List of detection dictionaries
        """
        try:
            results = self.model(frame, verbose=False)
            
            if not results or len(results) == 0:
                return []
            
            result = results[0]
            
            if result.boxes is None or len(result.boxes) == 0:
                return []
            
            detections = []
            for box in result.boxes:
                class_id = int(box.cls.cpu().numpy()[0])
                confidence = float(box.conf.cpu().numpy()[0])
                bbox = box.xyxy.cpu().numpy()[0].tolist()
                
                if target_classes is None or class_id in target_classes:
                    if confidence >= self.confidence_threshold:
                        detections.append({
                            'class_id': class_id,
                            'class_name': result.names[class_id],
                            'confidence': confidence,
                            'bbox': bbox
                        })
            
            return detections
        
        except Exception as e:
            logger.error(f"Error in object detection: {e}")
            return []


class DetectionSystem:
    """Combined detection system for pose and objects"""
    
    def __init__(self, pose_model: str = 'yolov8n-pose.pt',
                 object_model: str = 'yolov8n.pt',
                 pose_confidence: float = 0.5,
                 object_confidence: float = 0.6):
        """
        Initialize detection system
        
        Args:
            pose_model: Path to pose model
            object_model: Path to object detection model
            pose_confidence: Pose detection threshold
            object_confidence: Object detection threshold
        """
        self.pose_detector = PoseDetector(pose_model, pose_confidence)
        self.object_detector = ObjectDetector(object_model, object_confidence)
        
        logger.info("Detection system initialized")
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """
        Process frame for both pose and object detection
        
        Args:
            frame: Input image frame
            
        Returns:
            Dictionary with all detection results
        """
        # Detect pose
        pose_result = self.pose_detector.detect(frame)
        
        # Detect phone
        phone_detected = self.object_detector.detect_phone(frame)
        
        return {
            'pose': pose_result,
            'phone_detected': phone_detected,
            'person_detected': pose_result is not None and pose_result['detected']
        }
    
    def visualize(self, frame: np.ndarray, results: Dict) -> np.ndarray:
        """
        Visualize detection results on frame
        
        Args:
            frame: Input image
            results: Results from process_frame()
            
        Returns:
            Frame with visualizations
        """
        output = frame.copy()
        
        # Draw pose
        if results['pose']:
            output = self.pose_detector.draw_pose(output, results['pose'])
        
        # Draw phone indicator
        if results['phone_detected']:
            cv2.putText(output, "PHONE DETECTED", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Draw person indicator
        if results['person_detected']:
            cv2.putText(output, "Person Detected", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return output


def test_detection():
    """Test detection system with webcam"""
    print("Testing detection system...")
    print("Press 'q' to quit")
    
    detection_system = DetectionSystem()
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Failed to open camera")
        return
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process frame
            results = detection_system.process_frame(frame)
            
            # Visualize
            output = detection_system.visualize(frame, results)
            
            # Show results
            cv2.imshow("Detection Test", output)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("Detection test completed")


if __name__ == "__main__":
    test_detection()
