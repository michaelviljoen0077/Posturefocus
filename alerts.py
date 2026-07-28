"""
Alert module for PostureFocus
Handles desktop notifications and alerts
"""

import logging
from typing import Optional
from datetime import datetime
import platform

# Import notification libraries based on platform
try:
    from plyer import notification as plyer_notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    logging.warning("plyer not available")

try:
    from win10toast import ToastNotifier
    WIN10TOAST_AVAILABLE = True
except ImportError:
    WIN10TOAST_AVAILABLE = False
    logging.warning("win10toast not available")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AlertManager:
    """Manages desktop notifications and alerts"""
    
    def __init__(self, app_name: str = "PostureFocus"):
        """
        Initialize alert manager
        
        Args:
            app_name: Application name for notifications
        """
        self.app_name = app_name
        self.platform = platform.system()
        
        # Track last alert times to avoid spam
        self.last_alert_times = {}
        self.min_alert_interval = 60  # Minimum seconds between similar alerts
        
        # Initialize notification system
        if self.platform == "Windows" and WIN10TOAST_AVAILABLE:
            self.toaster = ToastNotifier()
            self.notification_method = "win10toast"
            logger.info("Using win10toast for notifications")
        elif PLYER_AVAILABLE:
            self.notification_method = "plyer"
            logger.info("Using plyer for notifications")
        else:
            self.notification_method = "console"
            logger.warning("No notification library available, using console output")
    
    def _can_send_alert(self, alert_type: str) -> bool:
        """
        Check if enough time has passed since last alert of this type
        
        Args:
            alert_type: Type of alert
            
        Returns:
            True if alert can be sent
        """
        if alert_type not in self.last_alert_times:
            return True
        
        last_time = self.last_alert_times[alert_type]
        elapsed = (datetime.now() - last_time).total_seconds()
        
        return elapsed >= self.min_alert_interval
    
    def _record_alert(self, alert_type: str):
        """Record that an alert was sent"""
        self.last_alert_times[alert_type] = datetime.now()
    
    def send_notification(self, title: str, message: str, 
                         alert_type: str = "general",
                         duration: int = 5) -> bool:
        """
        Send a desktop notification
        
        Args:
            title: Notification title
            message: Notification message
            alert_type: Type of alert (for rate limiting)
            duration: Duration in seconds
            
        Returns:
            True if notification was sent
        """
        # Check rate limiting
        if not self._can_send_alert(alert_type):
            logger.debug(f"Alert {alert_type} rate limited")
            return False
        
        try:
            if self.notification_method == "win10toast":
                # Windows 10 Toast Notification
                self.toaster.show_toast(
                    title,
                    message,
                    duration=duration,
                    threaded=True
                )
                
            elif self.notification_method == "plyer":
                # Cross-platform notification
                plyer_notification.notify(
                    title=title,
                    message=message,
                    app_name=self.app_name,
                    timeout=duration
                )
            
            else:
                # Console fallback
                print(f"\n[{self.app_name}] {title}")
                print(f"  {message}\n")
            
            self._record_alert(alert_type)
            logger.info(f"Notification sent: {title}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False
    
    def alert_bad_posture(self, posture_score: float, feedback: str):
        """
        Alert user about bad posture
        
        Args:
            posture_score: Current posture score
            feedback: Posture feedback message
        """
        self.send_notification(
            title="⚠️ Posture Alert",
            message=f"Score: {posture_score:.0f}/100\n{feedback}",
            alert_type="bad_posture",
            duration=5
        )
    
    def alert_take_break(self, focus_duration_minutes: int):
        """
        Alert user to take a break
        
        Args:
            focus_duration_minutes: How long user has been focused
        """
        self.send_notification(
            title="☕ Break Time",
            message=f"You've been focused for {focus_duration_minutes} minutes. Time for a break!",
            alert_type="break_reminder",
            duration=10
        )
    
    def alert_phone_distraction(self):
        """Alert user about phone usage"""
        self.send_notification(
            title="📱 Phone Detected",
            message="Put your phone away and stay focused!",
            alert_type="phone_distraction",
            duration=5
        )
    
    def alert_looking_away(self):
        """Alert user about looking away from screen"""
        self.send_notification(
            title="👀 Focus Alert",
            message="You've been looking away from your screen.",
            alert_type="looking_away",
            duration=5
        )
    
    def send_daily_summary(self, stats: dict):
        """
        Send daily summary notification
        
        Args:
            stats: Dictionary with daily statistics
        """
        focus_hours = stats.get('total_focus_hours', 0)
        posture_score = stats.get('average_posture_score', 0)
        
        message = (
            f"Focus Time: {focus_hours:.1f}h\n"
            f"Posture Score: {posture_score:.0f}/100\n"
            f"Great work today!"
        )
        
        self.send_notification(
            title="📊 Daily Summary",
            message=message,
            alert_type="daily_summary",
            duration=10
        )
    
    def alert_session_started(self):
        """Alert that monitoring session has started"""
        self.send_notification(
            title="✅ Monitoring Started",
            message="PostureFocus is now tracking your posture and focus.",
            alert_type="session_start",
            duration=3
        )
    
    def alert_session_ended(self, duration_minutes: int, 
                           focus_score: float, posture_score: float):
        """
        Alert that monitoring session has ended
        
        Args:
            duration_minutes: Session duration
            focus_score: Average focus score
            posture_score: Average posture score
        """
        message = (
            f"Duration: {duration_minutes} min\n"
            f"Focus: {focus_score:.0f}% | Posture: {posture_score:.0f}/100"
        )
        
        self.send_notification(
            title="🏁 Session Complete",
            message=message,
            alert_type="session_end",
            duration=8
        )
    
    def alert_milestone(self, message: str):
        """
        Alert user about a milestone or achievement
        
        Args:
            message: Milestone message
        """
        self.send_notification(
            title="🎉 Milestone Reached!",
            message=message,
            alert_type="milestone",
            duration=10
        )
    
    def set_min_alert_interval(self, seconds: int):
        """
        Set minimum interval between alerts of the same type
        
        Args:
            seconds: Minimum interval in seconds
        """
        self.min_alert_interval = seconds


class PostureAlertTracker:
    """Tracks bad posture duration and triggers alerts"""
    
    def __init__(self, alert_manager: AlertManager,
                 bad_posture_threshold_seconds: float = 120):
        """
        Initialize posture alert tracker
        
        Args:
            alert_manager: AlertManager instance
            bad_posture_threshold_seconds: Time threshold for bad posture alert
        """
        self.alert_manager = alert_manager
        self.threshold = bad_posture_threshold_seconds
        
        self.bad_posture_start = None
        self.last_alert_time = None
    
    def update(self, is_good_posture: bool, posture_score: float,
              feedback: str, current_time: float):
        """
        Update posture tracking and send alerts if needed
        
        Args:
            is_good_posture: Whether current posture is good
            posture_score: Current posture score
            feedback: Posture feedback message
            current_time: Current timestamp
        """
        if not is_good_posture:
            # Start tracking bad posture
            if self.bad_posture_start is None:
                self.bad_posture_start = current_time
            else:
                # Check if threshold exceeded
                duration = current_time - self.bad_posture_start
                if duration >= self.threshold:
                    # Send alert
                    self.alert_manager.alert_bad_posture(posture_score, feedback)
                    # Reset to avoid repeated alerts
                    self.bad_posture_start = current_time
        else:
            # Reset tracking
            self.bad_posture_start = None
    
    def reset(self):
        """Reset tracker state"""
        self.bad_posture_start = None


class BreakReminder:
    """Manages break reminders using Pomodoro technique"""
    
    def __init__(self, alert_manager: AlertManager,
                 focus_duration_minutes: int = 25,
                 short_break_minutes: int = 5,
                 long_break_minutes: int = 15,
                 sessions_before_long_break: int = 4):
        """
        Initialize break reminder
        
        Args:
            alert_manager: AlertManager instance
            focus_duration_minutes: Focus session duration
            short_break_minutes: Short break duration
            long_break_minutes: Long break duration
            sessions_before_long_break: Sessions before long break
        """
        self.alert_manager = alert_manager
        self.focus_duration = focus_duration_minutes * 60  # Convert to seconds
        self.short_break = short_break_minutes
        self.long_break = long_break_minutes
        self.sessions_before_long = sessions_before_long_break
        
        self.session_count = 0
        self.focus_start_time = None
        self.last_break_alert = None
    
    def start_focus_session(self, current_time: float):
        """
        Start a new focus session
        
        Args:
            current_time: Current timestamp
        """
        self.focus_start_time = current_time
    
    def update(self, current_time: float):
        """
        Update break reminder and send alerts if needed
        
        Args:
            current_time: Current timestamp
        """
        if self.focus_start_time is None:
            return
        
        duration = current_time - self.focus_start_time
        
        # Check if focus duration exceeded
        if duration >= self.focus_duration:
            self.session_count += 1
            
            # Determine break type
            if self.session_count % self.sessions_before_long == 0:
                break_duration = self.long_break
            else:
                break_duration = self.short_break
            
            # Send break reminder
            self.alert_manager.alert_take_break(int(duration / 60))
            
            # Reset for next session
            self.focus_start_time = current_time
    
    def reset(self):
        """Reset break reminder state"""
        self.focus_start_time = None


def test_alerts():
    """Test alert system"""
    print("Testing alert system...")
    
    alert_manager = AlertManager()
    
    print("\n1. Testing posture alert...")
    alert_manager.alert_bad_posture(45, "Pull your neck back | Level your shoulders")
    
    print("\n2. Testing break reminder...")
    alert_manager.alert_take_break(25)
    
    print("\n3. Testing phone distraction...")
    alert_manager.alert_phone_distraction()
    
    print("\n4. Testing session started...")
    alert_manager.alert_session_started()
    
    print("\n5. Testing session ended...")
    alert_manager.alert_session_ended(45, 85, 72)
    
    print("\n6. Testing daily summary...")
    stats = {
        'total_focus_hours': 5.5,
        'average_posture_score': 78
    }
    alert_manager.send_daily_summary(stats)
    
    print("\nAlert test completed")


if __name__ == "__main__":
    test_alerts()
