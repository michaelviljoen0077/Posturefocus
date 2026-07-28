"""
Capture module for PostureFocus
Handles webcam capture and frame management
"""

import cv2
import numpy as np
from threading import Thread, Event, Lock
import time
from typing import Optional, Callable
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CameraCapture:
    """Manages webcam capture in a separate thread"""
    
    def __init__(self, camera_id: int = 0, width: int = 640, 
                 height: int = 480, fps: int = 30):
        """
        Initialize camera capture
        
        Args:
            camera_id: Camera device ID (default: 0)
            width: Frame width in pixels
            height: Frame height in pixels
            fps: Target frames per second
        """
        self.camera_id = camera_id
        self.width = width
        self.height = height
        self.fps = fps
        
        self.cap = None
        self.current_frame = None
        self.frame_lock = Lock()
        
        self.capture_thread = None
        self.stop_event = Event()
        self.is_running = False
        
        self.frame_callbacks = []
        self.frame_count = 0
        self.start_time = None
    
    def start(self) -> bool:
        """
        Start camera capture
        
        Returns:
            True if successful, False otherwise
        """
        if self.is_running:
            logger.warning("Camera capture already running")
            return True
        
        # Try DirectShow backend first (more reliable on Windows)
        self.cap = cv2.VideoCapture(self.camera_id, cv2.CAP_DSHOW)
        
        if not self.cap.isOpened():
            logger.warning(f"Failed to open camera with DirectShow, trying default backend...")
            # Fallback to default backend
            self.cap = cv2.VideoCapture(self.camera_id)
        
        if not self.cap.isOpened():
            logger.error(f"Failed to open camera {self.camera_id}")
            logger.error("Please check:")
            logger.error("  1. Camera is connected and not used by another app")
            logger.error("  2. Camera permissions are granted")
            logger.error("  3. Try a different camera_id in config.json")
            return False
        
        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)
        
        # Verify camera is working by grabbing a test frame
        ret, test_frame = self.cap.read()
        if not ret or test_frame is None:
            logger.error("Camera opened but cannot read frames")
            logger.error("Camera may be in use by another application")
            self.cap.release()
            self.cap = None
            return False
        
        # Start capture thread
        self.stop_event.clear()
        self.is_running = True
        self.start_time = time.time()
        self.capture_thread = Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        
        logger.info(f"Camera capture started: {self.width}x{self.height} @ {self.fps}fps")
        return True
    
    def stop(self):
        """Stop camera capture"""
        if not self.is_running:
            return
        
        self.stop_event.set()
        self.is_running = False
        
        if self.capture_thread:
            self.capture_thread.join(timeout=2.0)
        
        if self.cap:
            self.cap.release()
            self.cap = None
        
        logger.info("Camera capture stopped")
    
    def _capture_loop(self):
        """Main capture loop running in separate thread"""
        frame_interval = 1.0 / self.fps
        
        while not self.stop_event.is_set():
            loop_start = time.time()
            
            # Capture frame
            ret, frame = self.cap.read()
            
            if not ret:
                logger.warning("Failed to capture frame")
                time.sleep(0.1)
                continue
            
            # Store frame
            with self.frame_lock:
                self.current_frame = frame.copy()
                self.frame_count += 1
            
            # Call registered callbacks
            for callback in self.frame_callbacks:
                try:
                    callback(frame)
                except Exception as e:
                    logger.error(f"Error in frame callback: {e}")
            
            # Maintain target FPS
            elapsed = time.time() - loop_start
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
    
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Get the most recent frame
        
        Returns:
            Frame as numpy array, or None if not available
        """
        with self.frame_lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
        return None
    
    def register_callback(self, callback: Callable[[np.ndarray], None]):
        """
        Register a callback to be called for each frame
        
        Args:
            callback: Function that takes a frame (numpy array) as input
        """
        self.frame_callbacks.append(callback)
    
    def unregister_callback(self, callback: Callable[[np.ndarray], None]):
        """Unregister a frame callback"""
        if callback in self.frame_callbacks:
            self.frame_callbacks.remove(callback)
    
    def get_stats(self) -> dict:
        """
        Get capture statistics
        
        Returns:
            Dictionary with statistics
        """
        if not self.start_time:
            return {
                'is_running': False,
                'frame_count': 0,
                'actual_fps': 0,
                'uptime_seconds': 0
            }
        
        uptime = time.time() - self.start_time
        actual_fps = self.frame_count / uptime if uptime > 0 else 0
        
        return {
            'is_running': self.is_running,
            'frame_count': self.frame_count,
            'actual_fps': round(actual_fps, 2),
            'uptime_seconds': round(uptime, 2)
        }
    
    def save_frame(self, filepath: str) -> bool:
        """
        Save current frame to file
        
        Args:
            filepath: Path to save image
            
        Returns:
            True if successful
        """
        frame = self.get_frame()
        if frame is not None:
            return cv2.imwrite(filepath, frame)
        return False
    
    def __enter__(self):
        """Context manager entry"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.stop()


def test_capture():
    """Test camera capture functionality"""
    print("Testing camera capture...")
    
    # First, list available cameras
    print("\nScanning for available cameras...")
    available_cameras = []
    for i in range(5):  # Check first 5 camera IDs
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                available_cameras.append(i)
                print(f"  ✓ Camera {i} available")
            cap.release()
    
    if not available_cameras:
        print("\n❌ No cameras found!")
        print("Please check:")
        print("  1. Camera is connected")
        print("  2. Camera is not being used by another application")
        print("  3. Camera permissions are granted")
        return
    
    print(f"\nFound {len(available_cameras)} camera(s): {available_cameras}")
    camera_id = available_cameras[0]
    print(f"Using camera {camera_id}...")
    
    capture = CameraCapture(camera_id=camera_id, width=640, height=480, fps=30)
    
    if not capture.start():
        print("Failed to start camera")
        return
    
    try:
        print("Capturing for 5 seconds...")
        time.sleep(5)
        
        stats = capture.get_stats()
        print(f"\nCapture Statistics:")
        print(f"  Frame count: {stats['frame_count']}")
        print(f"  Actual FPS: {stats['actual_fps']}")
        print(f"  Uptime: {stats['uptime_seconds']}s")
        
        # Display a frame
        frame = capture.get_frame()
        if frame is not None:
            print(f"  Frame shape: {frame.shape}")
            cv2.imshow("Test Frame", frame)
            print("\nPress any key to close window...")
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    
    finally:
        capture.stop()
        print("\nCamera test completed")


if __name__ == "__main__":
    test_capture()
