"""
Analysis module for PostureFocus
Calculates posture scores, angles, and determines focus state
"""

import numpy as np
from typing import Dict, Optional, Tuple
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FocusState(Enum):
    """Enumeration of possible focus states"""
    FOCUSED = "focused"
    DISTRACTED_PHONE = "distracted_phone"
    DISTRACTED_LOOKING_AWAY = "distracted_looking_away"
    AWAY = "away"
    UNKNOWN = "unknown"


class PostureAnalyzer:
    """Analyzes pose keypoints to calculate posture quality"""
    
    def __init__(self, 
                 shoulder_angle_threshold: float = 10.0,
                 neck_angle_threshold: float = 15.0):
        """
        Initialize posture analyzer
        
        Args:
            shoulder_angle_threshold: Max shoulder angle difference for good posture (degrees)
            neck_angle_threshold: Max neck forward angle for good posture (degrees)
        """
        self.shoulder_angle_threshold = shoulder_angle_threshold
        self.neck_angle_threshold = neck_angle_threshold
    
    def calculate_angle(self, p1: Tuple[float, float], 
                       p2: Tuple[float, float],
                       p3: Tuple[float, float]) -> float:
        """
        Calculate angle between three points
        
        Args:
            p1, p2, p3: Points as (x, y) tuples, p2 is the vertex
            
        Returns:
            Angle in degrees
        """
        # Calculate vectors
        v1 = np.array([p1[0] - p2[0], p1[1] - p2[1]])
        v2 = np.array([p3[0] - p2[0], p3[1] - p2[1]])
        
        # Calculate angle
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
        angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))
        
        return np.degrees(angle)
    
    def calculate_shoulder_angle(self, keypoints: Dict) -> Optional[float]:
        """
        Calculate shoulder levelness (difference in y-coordinates)
        
        Args:
            keypoints: Pose keypoints dictionary
            
        Returns:
            Shoulder angle difference in degrees, or None if not available
        """
        left_shoulder = keypoints.get('left_shoulder')
        right_shoulder = keypoints.get('right_shoulder')
        
        if not left_shoulder or not right_shoulder:
            return None
        
        if not left_shoulder['visible'] or not right_shoulder['visible']:
            return None
        
        # Calculate angle from horizontal
        dy = abs(left_shoulder['y'] - right_shoulder['y'])
        dx = abs(left_shoulder['x'] - right_shoulder['x'])
        
        angle = np.degrees(np.arctan2(dy, dx + 1e-6))
        return angle
    
    def calculate_neck_angle(self, keypoints: Dict) -> Optional[float]:
        """
        Calculate neck forward angle (ear-shoulder-hip alignment)
        
        Args:
            keypoints: Pose keypoints dictionary
            
        Returns:
            Neck forward angle in degrees, or None if not available
        """
        # Use average of left and right sides
        left_ear = keypoints.get('left_ear')
        left_shoulder = keypoints.get('left_shoulder')
        left_hip = keypoints.get('left_hip')
        
        right_ear = keypoints.get('right_ear')
        right_shoulder = keypoints.get('right_shoulder')
        right_hip = keypoints.get('right_hip')
        
        angles = []
        
        # Calculate left side
        if (left_ear and left_shoulder and left_hip and
            left_ear['visible'] and left_shoulder['visible'] and left_hip['visible']):
            
            # Ideal angle should be close to 180° (straight)
            # Lower angle means neck is forward
            angle = self.calculate_angle(
                (left_ear['x'], left_ear['y']),
                (left_shoulder['x'], left_shoulder['y']),
                (left_hip['x'], left_hip['y'])
            )
            # Convert to forward angle (deviation from 180°)
            forward_angle = 180 - angle
            angles.append(forward_angle)
        
        # Calculate right side
        if (right_ear and right_shoulder and right_hip and
            right_ear['visible'] and right_shoulder['visible'] and right_hip['visible']):
            
            angle = self.calculate_angle(
                (right_ear['x'], right_ear['y']),
                (right_shoulder['x'], right_shoulder['y']),
                (right_hip['x'], right_hip['y'])
            )
            forward_angle = 180 - angle
            angles.append(forward_angle)
        
        if not angles:
            return None
        
        return np.mean(angles)
    
    def calculate_head_tilt(self, keypoints: Dict) -> Optional[float]:
        """
        Calculate head tilt angle
        
        Args:
            keypoints: Pose keypoints dictionary
            
        Returns:
            Head tilt angle in degrees, or None if not available
        """
        left_ear = keypoints.get('left_ear')
        right_ear = keypoints.get('right_ear')
        
        if not left_ear or not right_ear:
            return None
        
        if not left_ear['visible'] or not right_ear['visible']:
            return None
        
        # Calculate angle from horizontal
        dy = abs(left_ear['y'] - right_ear['y'])
        dx = abs(left_ear['x'] - right_ear['x'])
        
        angle = np.degrees(np.arctan2(dy, dx + 1e-6))
        return angle
    
    def calculate_posture_score(self, keypoints: Dict) -> Dict:
        """
        Calculate overall posture score and component angles
        
        Args:
            keypoints: Pose keypoints dictionary
            
        Returns:
            Dictionary with posture score and angles
        """
        shoulder_angle = self.calculate_shoulder_angle(keypoints)
        neck_angle = self.calculate_neck_angle(keypoints)
        head_tilt = self.calculate_head_tilt(keypoints)
        
        # Calculate component scores (0-100)
        scores = []
        
        if shoulder_angle is not None:
            # Good if angle < threshold
            shoulder_score = max(0, 100 - (shoulder_angle / self.shoulder_angle_threshold * 100))
            scores.append(shoulder_score)
        
        if neck_angle is not None:
            # Good if angle < threshold
            neck_score = max(0, 100 - (neck_angle / self.neck_angle_threshold * 100))
            scores.append(neck_score)
        
        if head_tilt is not None:
            # Good if tilt is minimal
            tilt_score = max(0, 100 - (head_tilt / 15.0 * 100))
            scores.append(tilt_score)
        
        # Overall score is average of component scores
        overall_score = np.mean(scores) if scores else 0
        
        return {
            'overall_score': float(np.clip(overall_score, 0, 100)),
            'shoulder_angle': float(shoulder_angle) if shoulder_angle is not None else None,
            'neck_angle': float(neck_angle) if neck_angle is not None else None,
            'head_tilt': float(head_tilt) if head_tilt is not None else None,
            'is_good_posture': overall_score >= 70
        }
    
    def get_posture_feedback(self, posture_data: Dict) -> str:
        """
        Get human-readable feedback on posture
        
        Args:
            posture_data: Output from calculate_posture_score()
            
        Returns:
            Feedback string
        """
        feedback = []
        
        if posture_data['shoulder_angle'] is not None:
            if posture_data['shoulder_angle'] > self.shoulder_angle_threshold:
                feedback.append("Level your shoulders")
        
        if posture_data['neck_angle'] is not None:
            if posture_data['neck_angle'] > self.neck_angle_threshold:
                feedback.append("Pull your neck back")
        
        if posture_data['head_tilt'] is not None:
            if posture_data['head_tilt'] > 10:
                feedback.append("Straighten your head")
        
        if not feedback:
            return "Great posture!"
        
        return " | ".join(feedback)


class FocusAnalyzer:
    """Analyzes user state to determine focus level"""
    
    def __init__(self,
                 looking_away_threshold: float = 45.0,
                 looking_away_duration: float = 10.0):
        """
        Initialize focus analyzer
        
        Args:
            looking_away_threshold: Head turn angle threshold (degrees)
            looking_away_duration: Time threshold for looking away (seconds)
        """
        self.looking_away_threshold = looking_away_threshold
        self.looking_away_duration = looking_away_duration
        
        self.looking_away_start = None
        self.current_state = FocusState.UNKNOWN
    
    def calculate_head_orientation(self, keypoints: Dict) -> Optional[float]:
        """
        Calculate horizontal head orientation angle
        
        Args:
            keypoints: Pose keypoints dictionary
            
        Returns:
            Head orientation angle in degrees (0 = forward, negative = left, positive = right)
        """
        nose = keypoints.get('nose')
        left_ear = keypoints.get('left_ear')
        right_ear = keypoints.get('right_ear')
        
        if not nose or not left_ear or not right_ear:
            return None
        
        if not nose['visible'] or not left_ear['visible'] or not right_ear['visible']:
            return None
        
        # Calculate head orientation based on ear positions relative to nose
        left_dist = np.sqrt((nose['x'] - left_ear['x'])**2 + (nose['y'] - left_ear['y'])**2)
        right_dist = np.sqrt((nose['x'] - right_ear['x'])**2 + (nose['y'] - right_ear['y'])**2)
        
        # If distances are significantly different, head is turned
        dist_diff = right_dist - left_dist
        
        # Normalize to approximate angle
        # This is a simplified estimation
        max_dist = max(left_dist, right_dist) + 1e-6
        orientation = (dist_diff / max_dist) * 90  # Scale to degrees
        
        return float(orientation)
    
    def determine_focus_state(self, 
                             person_detected: bool,
                             phone_detected: bool,
                             keypoints: Optional[Dict],
                             current_time: float) -> FocusState:
        """
        Determine current focus state
        
        Args:
            person_detected: Whether person is detected
            phone_detected: Whether phone is detected
            keypoints: Pose keypoints (if person detected)
            current_time: Current timestamp
            
        Returns:
            Current focus state
        """
        # Person not detected = away
        if not person_detected:
            self.looking_away_start = None
            self.current_state = FocusState.AWAY
            return self.current_state
        
        # Phone detected = distracted by phone
        if phone_detected:
            self.looking_away_start = None
            self.current_state = FocusState.DISTRACTED_PHONE
            return self.current_state
        
        # Check head orientation
        if keypoints:
            head_angle = self.calculate_head_orientation(keypoints)
            
            if head_angle is not None:
                # Check if looking away
                if abs(head_angle) > self.looking_away_threshold:
                    if self.looking_away_start is None:
                        self.looking_away_start = current_time
                    else:
                        # Check if looking away for too long
                        duration = current_time - self.looking_away_start
                        if duration >= self.looking_away_duration:
                            self.current_state = FocusState.DISTRACTED_LOOKING_AWAY
                            return self.current_state
                else:
                    # Looking forward
                    self.looking_away_start = None
                    self.current_state = FocusState.FOCUSED
                    return self.current_state
        
        # Default to focused if person present and no distractions
        self.looking_away_start = None
        self.current_state = FocusState.FOCUSED
        return self.current_state
    
    def reset(self):
        """Reset focus analyzer state"""
        self.looking_away_start = None
        self.current_state = FocusState.UNKNOWN


class AnalysisSystem:
    """Combined analysis system for posture and focus"""
    
    def __init__(self,
                 shoulder_threshold: float = 10.0,
                 neck_threshold: float = 15.0,
                 looking_away_threshold: float = 45.0,
                 looking_away_duration: float = 10.0):
        """Initialize analysis system"""
        self.posture_analyzer = PostureAnalyzer(
            shoulder_threshold, neck_threshold
        )
        self.focus_analyzer = FocusAnalyzer(
            looking_away_threshold, looking_away_duration
        )
        
        logger.info("Analysis system initialized")
    
    def analyze(self, detection_results: Dict, current_time: float) -> Dict:
        """
        Analyze detection results
        
        Args:
            detection_results: Output from DetectionSystem.process_frame()
            current_time: Current timestamp
            
        Returns:
            Dictionary with analysis results
        """
        person_detected = detection_results['person_detected']
        phone_detected = detection_results['phone_detected']
        pose = detection_results['pose']
        
        # Initialize result
        result = {
            'person_detected': person_detected,
            'phone_detected': phone_detected,
            'posture': None,
            'focus_state': FocusState.UNKNOWN,
            'timestamp': current_time
        }
        
        # Analyze posture if person detected
        if person_detected and pose:
            keypoints = pose['keypoints']
            result['posture'] = self.posture_analyzer.calculate_posture_score(keypoints)
            result['posture']['feedback'] = self.posture_analyzer.get_posture_feedback(result['posture'])
        
        # Determine focus state
        keypoints = pose['keypoints'] if pose else None
        result['focus_state'] = self.focus_analyzer.determine_focus_state(
            person_detected, phone_detected, keypoints, current_time
        )
        
        return result
    
    def reset(self):
        """Reset analysis state"""
        self.focus_analyzer.reset()


def test_analysis():
    """Test analysis with sample data"""
    print("Testing analysis system...")
    
    # Sample keypoints (approximate positions for good posture)
    sample_keypoints = {
        'nose': {'x': 320, 'y': 150, 'confidence': 0.9, 'visible': True},
        'left_eye': {'x': 310, 'y': 140, 'confidence': 0.9, 'visible': True},
        'right_eye': {'x': 330, 'y': 140, 'confidence': 0.9, 'visible': True},
        'left_ear': {'x': 300, 'y': 150, 'confidence': 0.9, 'visible': True},
        'right_ear': {'x': 340, 'y': 150, 'confidence': 0.9, 'visible': True},
        'left_shoulder': {'x': 280, 'y': 250, 'confidence': 0.9, 'visible': True},
        'right_shoulder': {'x': 360, 'y': 250, 'confidence': 0.9, 'visible': True},
        'left_hip': {'x': 290, 'y': 400, 'confidence': 0.9, 'visible': True},
        'right_hip': {'x': 350, 'y': 400, 'confidence': 0.9, 'visible': True},
    }
    
    analyzer = PostureAnalyzer()
    posture = analyzer.calculate_posture_score(sample_keypoints)
    
    print("\nPosture Analysis:")
    print(f"  Overall Score: {posture['overall_score']:.1f}/100")
    print(f"  Shoulder Angle: {posture['shoulder_angle']:.1f}°")
    print(f"  Neck Angle: {posture['neck_angle']:.1f}°")
    print(f"  Head Tilt: {posture['head_tilt']:.1f}°")
    print(f"  Good Posture: {posture['is_good_posture']}")
    print(f"  Feedback: {analyzer.get_posture_feedback(posture)}")
    
    # Test focus analyzer
    focus_analyzer = FocusAnalyzer()
    
    print("\nFocus Analysis:")
    state = focus_analyzer.determine_focus_state(True, False, sample_keypoints, 0)
    print(f"  State: {state.value}")
    
    state = focus_analyzer.determine_focus_state(True, True, sample_keypoints, 0)
    print(f"  With phone: {state.value}")
    
    state = focus_analyzer.determine_focus_state(False, False, None, 0)
    print(f"  Away: {state.value}")
    
    print("\nAnalysis test completed")


if __name__ == "__main__":
    test_analysis()
