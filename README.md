# PostureFocus - Smart Productivity Monitor

AI-powered desktop assistant that monitors your posture quality and focus patterns during work sessions, providing real-time feedback and productivity insights.

## Features

### Posture Monitoring
- Detects slouching, neck forward position, and uneven shoulders
- Real-time posture score (0-100)
- Alerts when bad posture detected for >2 minutes
- Tracks posture quality over time

### Focus Tracking
- Detects when user is present at desk vs away
- Tracks phone usage (holding phone in frame)
- Monitors looking away from screen (head orientation)
- Focus sessions with break reminders (Pomodoro style)

### Analytics Dashboard
- Daily/weekly posture quality graphs
- Focus time vs distraction time breakdown
- Patterns: best focus hours, common distractions
- Streak tracking for good posture days

### Notifications
- Desktop alerts for posture correction
- Break reminders after X minutes focused
- Daily summary reports

## Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python main.py
```

## Usage

### Start Monitoring
```bash
python main.py --monitor
```

### View Dashboard
```bash
python main.py --dashboard
```

### Export Reports
```bash
python main.py --export --format csv --days 7
```

### Privacy Mode
```bash
python main.py --privacy-mode
```

## Configuration

Edit `config.json` to customize:
- Posture detection thresholds
- Break reminder intervals
- Notification preferences
- Camera settings

## Architecture

- **Capture Module**: Continuous webcam monitoring
- **Detection Module**: YOLO-based person/phone detection and pose estimation
- **Analysis Module**: Posture angle calculations and focus state determination
- **Data Module**: SQLite database for session and analytics storage
- **Alert Module**: Desktop notification system
- **Dashboard Module**: Visualization and reporting interface

## Privacy

- All data is stored locally
- Camera feed is never recorded or transmitted
- Privacy mode allows viewing stats without camera access
- System tray icon shows monitoring status

## Tech Stack

- OpenCV - Webcam capture
- YOLOv8 (Ultralytics) - Person/phone detection and pose estimation
- NumPy - Pose angle calculations
- Matplotlib/Plotly - Analytics visualization
- SQLite3 - Local data storage
- Plyer/Win10Toast - Desktop notifications
- Tkinter - Dashboard GUI

## License

MIT License
