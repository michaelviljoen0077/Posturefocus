"""
Monitor service for PostureFocus
Main monitoring service that integrates all modules
"""

import json
import time
import logging
from threading import Thread, Event
from datetime import datetime
from typing import Optional

from capture import CameraCapture
from detection import DetectionSystem
from analysis import AnalysisSystem, FocusState
from database import Database
from alerts import AlertManager, PostureAlertTracker, BreakReminder

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MonitorService:
    """Main monitoring service for PostureFocus"""
    
    def __init__(self, config_path: str = "config.json"):
        """
        Initialize monitor service
        
        Args:
            config_path: Path to configuration file
        """
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        # Initialize components
        self.db = Database(self.config['database']['path'])
        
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
        
        self.alert_manager = AlertManager()
        
        self.posture_tracker = PostureAlertTracker(
            self.alert_manager,
            posture_cfg['bad_posture_alert_threshold_minutes'] * 60
        )
        
        pomodoro_cfg = self.config['pomodoro']
        self.break_reminder = BreakReminder(
            self.alert_manager,
            pomodoro_cfg['focus_duration_minutes'],
            pomodoro_cfg['short_break_minutes'],
            pomodoro_cfg['long_break_minutes'],
            pomodoro_cfg['sessions_before_long_break']
        ) if pomodoro_cfg['enabled'] else None
        
        # Service state
        self.is_running = False
        self.current_session_id = None
        self.last_posture_log_time = 0
        self.last_state = FocusState.UNKNOWN
        self.state_start_time = 0
        
        self.monitor_thread = None
        self.stop_event = Event()
        
        logger.info("Monitor service initialized")
    
    def start(self):
        """Start monitoring service"""
        if self.is_running:
            logger.warning("Monitor service already running")
            return False
        
        # Start camera
        if not self.camera.start():
            logger.error("Failed to start camera")
            return False
        
        # Create new session
        self.current_session_id = self.db.create_session()
        logger.info(f"Created session {self.current_session_id}")
        
        # Start monitoring thread
        self.is_running = True
        self.stop_event.clear()
        self.monitor_thread = Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        # Initialize state
        self.last_state = FocusState.UNKNOWN
        self.state_start_time = time.time()
        self.last_posture_log_time = time.time()
        
        # Start break reminder
        if self.break_reminder:
            self.break_reminder.start_focus_session(time.time())
        
        # Send notification
        if self.config['notifications']['posture_alerts']:
            self.alert_manager.alert_session_started()
        
        logger.info("Monitor service started")
        return True
    
    def stop(self):
        """Stop monitoring service"""
        if not self.is_running:
            return
        
        self.is_running = False
        self.stop_event.set()
        
        # Wait for monitor thread
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        
        # Stop camera
        self.camera.stop()
        
        # End session
        if self.current_session_id:
            self.db.end_session(self.current_session_id)
            
            # Get session stats
            session = self.db.get_active_session()
            if session:
                duration_minutes = session['total_duration_seconds'] / 60
                focus_score = session['focus_score']
                posture_score = session['average_posture_score']
                
                # Send notification
                if self.config['notifications']['posture_alerts']:
                    self.alert_manager.alert_session_ended(
                        int(duration_minutes), focus_score, posture_score
                    )
        
        logger.info("Monitor service stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        update_interval = self.config['posture']['update_interval_seconds']
        
        while not self.stop_event.is_set():
            try:
                # Get current frame
                frame = self.camera.get_frame()
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                current_time = time.time()
                
                # Detect pose and objects
                detection_results = self.detector.process_frame(frame)
                
                # Analyze results
                analysis_results = self.analyzer.analyze(detection_results, current_time)
                
                # Process results
                self._process_analysis(analysis_results, current_time)
                
                # Update break reminder
                if self.break_reminder and self.config['pomodoro']['enabled']:
                    self.break_reminder.update(current_time)
                
                # Sleep to maintain update interval
                time.sleep(update_interval)
            
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
                time.sleep(1.0)
    
    def _process_analysis(self, results: dict, current_time: float):
        """
        Process analysis results and update database/alerts
        
        Args:
            results: Analysis results
            current_time: Current timestamp
        """
        # Log posture if person detected
        if results['posture']:
            posture = results['posture']
            
            # Log to database (every N seconds)
            time_since_last_log = current_time - self.last_posture_log_time
            if time_since_last_log >= self.config['posture']['update_interval_seconds']:
                self.db.log_posture(
                    self.current_session_id,
                    posture['overall_score'],
                    posture['shoulder_angle'] or 0,
                    posture['neck_angle'] or 0,
                    posture['head_tilt'] or 0,
                    1.0  # Confidence
                )
                self.last_posture_log_time = current_time
            
            # Check for bad posture alerts
            if self.config['notifications']['posture_alerts']:
                self.posture_tracker.update(
                    posture['is_good_posture'],
                    posture['overall_score'],
                    posture['feedback'],
                    current_time
                )
        
        # Track focus state changes
        current_state = results['focus_state']
        
        if current_state != self.last_state:
            # Log state transition
            duration = int(current_time - self.state_start_time)
            
            # Log previous state event
            if self.last_state != FocusState.UNKNOWN:
                event_type = self._get_event_type(self.last_state)
                event_subtype = self._get_event_subtype(self.last_state)
                
                self.db.log_event(
                    self.current_session_id,
                    event_type,
                    event_subtype,
                    duration
                )
            
            # Send alerts for distractions
            if self.config['notifications']['posture_alerts']:
                if current_state == FocusState.DISTRACTED_PHONE:
                    self.alert_manager.alert_phone_distraction()
                elif current_state == FocusState.DISTRACTED_LOOKING_AWAY:
                    self.alert_manager.alert_looking_away()
            
            # Update state
            self.last_state = current_state
            self.state_start_time = current_time
    
    def _get_event_type(self, state: FocusState) -> str:
        """Get event type from focus state"""
        if state == FocusState.FOCUSED:
            return "focus"
        elif state in [FocusState.DISTRACTED_PHONE, FocusState.DISTRACTED_LOOKING_AWAY]:
            return "distraction"
        elif state == FocusState.AWAY:
            return "away"
        return "unknown"
    
    def _get_event_subtype(self, state: FocusState) -> Optional[str]:
        """Get event subtype from focus state"""
        if state == FocusState.DISTRACTED_PHONE:
            return "phone"
        elif state == FocusState.DISTRACTED_LOOKING_AWAY:
            return "looking_away"
        return None
    
    def get_current_stats(self) -> dict:
        """Get current session statistics"""
        if not self.current_session_id:
            return {}
        
        session = self.db.get_active_session()
        if not session:
            return {}
        
        # Calculate current duration
        start_time = datetime.fromisoformat(session['start_time'])
        duration = (datetime.now() - start_time).total_seconds()
        
        # Get recent posture logs
        recent_logs = self.db.get_posture_logs(
            session_id=self.current_session_id
        )[-10:]  # Last 10 logs
        
        avg_posture = 0
        if recent_logs:
            avg_posture = sum(log['posture_score'] for log in recent_logs) / len(recent_logs)
        
        return {
            'session_id': self.current_session_id,
            'duration_minutes': int(duration / 60),
            'current_posture_score': avg_posture,
            'current_state': self.last_state.value,
            'is_running': self.is_running
        }
    
    def __enter__(self):
        """Context manager entry"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.stop()


def test_monitor():
    """Test monitor service"""
    print("Testing monitor service...")
    print("Monitoring for 30 seconds...")
    print("Press Ctrl+C to stop early")
    
    try:
        with MonitorService() as monitor:
            start_time = time.time()
            
            while time.time() - start_time < 30:
                time.sleep(5)
                stats = monitor.get_current_stats()
                
                print(f"\nCurrent Stats:")
                print(f"  Duration: {stats.get('duration_minutes', 0)} min")
                print(f"  Posture Score: {stats.get('current_posture_score', 0):.1f}/100")
                print(f"  State: {stats.get('current_state', 'unknown')}")
    
    except KeyboardInterrupt:
        print("\nStopped by user")
    
    print("\nMonitor test completed")


if __name__ == "__main__":
    test_monitor()
