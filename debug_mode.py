"""
Debug mode for PostureFocus
Live visualization of camera feed with detection overlays
"""

import cv2
import time
import numpy as np
from datetime import datetime

from capture import CameraCapture
from detection import DetectionSystem
from analysis import AnalysisSystem, FocusState
import json


class DebugVisualizer:
    """Live visualization for debugging detection and analysis"""
    
    def __init__(self, config_path: str = "config.json"):
        """Initialize debug visualizer"""
        # Load config
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        # Initialize components
        camera_cfg = self.config['camera']
        self.camera = CameraCapture(
            camera_id=camera_cfg['device_id'],
            width=camera_cfg['width'],
            height=camera_cfg['height'],
            fps=camera_cfg['fps']
        )
        
        self.detector = DetectionSystem(
            pose_model=self.config['model']['pose_model'],
            object_model=self.config['model']['object_model'],
            pose_confidence=self.config['posture']['min_confidence'],
            object_confidence=self.config['focus']['phone_detection_confidence']
        )
        
        posture_cfg = self.config['posture']
        focus_cfg = self.config['focus']
        self.analyzer = AnalysisSystem(
            shoulder_threshold=posture_cfg['shoulder_angle_threshold_degrees'],
            neck_threshold=posture_cfg['neck_angle_threshold_degrees'],
            looking_away_threshold=focus_cfg['looking_away_threshold_degrees'],
            looking_away_duration=focus_cfg['looking_away_threshold_seconds']
        )
        
        # Stats
        self.frame_count = 0
        self.start_time = None
        
    def draw_text_box(self, frame, text, position, font_scale=0.6, 
                     thickness=2, bg_color=(0, 0, 0), text_color=(255, 255, 255)):
        """Draw text with background box"""
        font = cv2.FONT_HERSHEY_SIMPLEX
        
        # Get text size
        (text_width, text_height), baseline = cv2.getTextSize(
            text, font, font_scale, thickness
        )
        
        # Draw background rectangle
        x, y = position
        padding = 5
        cv2.rectangle(frame,
                     (x - padding, y - text_height - padding),
                     (x + text_width + padding, y + baseline + padding),
                     bg_color, -1)
        
        # Draw text
        cv2.putText(frame, text, (x, y), font, font_scale, 
                   text_color, thickness)
        
        return text_height + baseline + padding * 2
    
    def draw_stats_panel(self, frame, analysis_results, fps):
        """Draw statistics panel on frame"""
        x, y = 10, 30
        line_height = 30
        
        # Title
        h = self.draw_text_box(frame, "PostureFocus Debug Mode", (x, y),
                               font_scale=0.7, thickness=2,
                               bg_color=(33, 150, 243), text_color=(255, 255, 255))
        y += h + 10
        
        # FPS
        self.draw_text_box(frame, f"FPS: {fps:.1f}", (x, y),
                          bg_color=(0, 0, 0), text_color=(0, 255, 0))
        y += line_height
        
        # Person Detection
        person_detected = analysis_results['person_detected']
        color = (0, 255, 0) if person_detected else (0, 0, 255)
        status = "YES" if person_detected else "NO"
        self.draw_text_box(frame, f"Person: {status}", (x, y),
                          bg_color=(0, 0, 0), text_color=color)
        y += line_height
        
        # Phone Detection
        phone_detected = analysis_results['phone_detected']
        color = (0, 0, 255) if phone_detected else (0, 255, 0)
        status = "YES" if phone_detected else "NO"
        self.draw_text_box(frame, f"Phone: {status}", (x, y),
                          bg_color=(0, 0, 0), text_color=color)
        y += line_height
        
        # Posture Score
        if analysis_results['posture']:
            posture = analysis_results['posture']
            score = posture['overall_score']
            
            # Color based on score
            if score >= 70:
                color = (0, 255, 0)  # Green
            elif score >= 50:
                color = (0, 255, 255)  # Yellow
            else:
                color = (0, 0, 255)  # Red
            
            self.draw_text_box(frame, f"Posture: {score:.0f}/100", (x, y),
                              bg_color=(0, 0, 0), text_color=color)
            y += line_height
            
            # Detailed angles
            if posture['shoulder_angle'] is not None:
                self.draw_text_box(frame, 
                                  f"  Shoulder: {posture['shoulder_angle']:.1f}deg", 
                                  (x, y), font_scale=0.5,
                                  bg_color=(0, 0, 0), text_color=(200, 200, 200))
                y += 25
            
            if posture['neck_angle'] is not None:
                self.draw_text_box(frame, 
                                  f"  Neck: {posture['neck_angle']:.1f}deg", 
                                  (x, y), font_scale=0.5,
                                  bg_color=(0, 0, 0), text_color=(200, 200, 200))
                y += 25
            
            if posture['head_tilt'] is not None:
                self.draw_text_box(frame, 
                                  f"  Head Tilt: {posture['head_tilt']:.1f}deg", 
                                  (x, y), font_scale=0.5,
                                  bg_color=(0, 0, 0), text_color=(200, 200, 200))
                y += 25
            
            # Feedback
            self.draw_text_box(frame, f"  {posture['feedback']}", 
                              (x, y), font_scale=0.5,
                              bg_color=(0, 0, 0), text_color=(255, 255, 0))
            y += 25
        else:
            self.draw_text_box(frame, "Posture: N/A", (x, y),
                              bg_color=(0, 0, 0), text_color=(128, 128, 128))
            y += line_height
        
        # Focus State
        state = analysis_results['focus_state']
        state_colors = {
            FocusState.FOCUSED: (0, 255, 0),
            FocusState.DISTRACTED_PHONE: (0, 0, 255),
            FocusState.DISTRACTED_LOOKING_AWAY: (0, 165, 255),
            FocusState.AWAY: (128, 128, 128),
            FocusState.UNKNOWN: (100, 100, 100)
        }
        color = state_colors.get(state, (255, 255, 255))
        self.draw_text_box(frame, f"State: {state.value.upper()}", (x, y),
                          bg_color=(0, 0, 0), text_color=color)
        y += line_height
        
        # Instructions
        y = frame.shape[0] - 40
        self.draw_text_box(frame, "Press 'q' to quit | 's' to screenshot", 
                          (x, y), font_scale=0.5,
                          bg_color=(0, 0, 0), text_color=(200, 200, 200))
    
    def draw_pose_skeleton(self, frame, pose_result):
        """Draw pose skeleton on frame"""
        if not pose_result or not pose_result['detected']:
            return
        
        keypoints = pose_result['keypoints']
        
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
            ('left_shoulder', 'nose'),
            ('right_shoulder', 'nose'),
        ]
        
        # Draw skeleton lines
        for pt1_name, pt2_name in skeleton:
            if pt1_name in keypoints and pt2_name in keypoints:
                pt1 = keypoints[pt1_name]
                pt2 = keypoints[pt2_name]
                
                if pt1['visible'] and pt2['visible']:
                    cv2.line(frame,
                           (int(pt1['x']), int(pt1['y'])),
                           (int(pt2['x']), int(pt2['y'])),
                           (0, 255, 0), 3)
        
        # Draw keypoints
        for name, kp in keypoints.items():
            if kp['visible']:
                # Color based on confidence
                conf = kp['confidence']
                if conf > 0.7:
                    color = (0, 255, 0)  # Green - high confidence
                elif conf > 0.5:
                    color = (0, 255, 255)  # Yellow - medium
                else:
                    color = (0, 165, 255)  # Orange - low
                
                cv2.circle(frame, (int(kp['x']), int(kp['y'])), 
                          6, color, -1)
                cv2.circle(frame, (int(kp['x']), int(kp['y'])), 
                          8, (255, 255, 255), 2)
    
    def run(self):
        """Run debug visualizer"""
        print("=" * 60)
        print("PostureFocus Debug Mode")
        print("=" * 60)
        print("\nStarting camera...")
        
        if not self.camera.start():
            print("❌ Failed to start camera")
            return
        
        print("✓ Camera started")
        print("\nControls:")
        print("  'q' - Quit")
        print("  's' - Save screenshot")
        print("  'p' - Pause/Resume")
        print("\nPress any key in the window to start...\n")
        
        self.start_time = time.time()
        paused = False
        
        try:
            while True:
                if not paused:
                    # Get frame
                    frame = self.camera.get_frame()
                    if frame is None:
                        time.sleep(0.01)
                        continue
                    
                    # Make a copy for visualization
                    vis_frame = frame.copy()
                    
                    # Detect
                    detection_results = self.detector.process_frame(frame)
                    
                    # Analyze
                    current_time = time.time()
                    analysis_results = self.analyzer.analyze(detection_results, current_time)
                    
                    # Draw pose skeleton
                    if detection_results['pose']:
                        self.draw_pose_skeleton(vis_frame, detection_results['pose'])
                    
                    # Calculate FPS
                    self.frame_count += 1
                    elapsed = current_time - self.start_time
                    fps = self.frame_count / elapsed if elapsed > 0 else 0
                    
                    # Draw stats panel
                    self.draw_stats_panel(vis_frame, analysis_results, fps)
                    
                    # Display
                    cv2.imshow("PostureFocus Debug", vis_frame)
                else:
                    # Show paused message
                    if frame is not None:
                        paused_frame = frame.copy()
                        h, w = paused_frame.shape[:2]
                        cv2.putText(paused_frame, "PAUSED - Press 'p' to resume", 
                                   (w//2 - 200, h//2),
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                        cv2.imshow("PostureFocus Debug", paused_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('q'):
                    print("\nQuitting...")
                    break
                elif key == ord('s'):
                    # Save screenshot
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"debug_screenshot_{timestamp}.png"
                    cv2.imwrite(filename, vis_frame if not paused else paused_frame)
                    print(f"📸 Screenshot saved: {filename}")
                elif key == ord('p'):
                    paused = not paused
                    print("⏸️  Paused" if paused else "▶️  Resumed")
        
        except KeyboardInterrupt:
            print("\n\nStopped by user")
        
        finally:
            self.camera.stop()
            cv2.destroyAllWindows()
            
            # Print final stats
            elapsed = time.time() - self.start_time
            avg_fps = self.frame_count / elapsed if elapsed > 0 else 0
            print(f"\nDebug Session Stats:")
            print(f"  Duration: {elapsed:.1f}s")
            print(f"  Frames processed: {self.frame_count}")
            print(f"  Average FPS: {avg_fps:.1f}")


def main():
    """Run debug mode"""
    visualizer = DebugVisualizer()
    visualizer.run()


if __name__ == "__main__":
    main()
