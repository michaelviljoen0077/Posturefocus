# PostureFocus - Quick Start Guide

## Installation

1. **Install Python 3.8 or higher**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **First-time setup:**
   - The application will automatically download YOLOv8 models on first run
   - Ensure your webcam is connected and accessible

## Usage

### Start Monitoring Session

Monitor your posture and focus indefinitely:
```bash
python main.py monitor
```

Monitor for a specific duration (e.g., 25 minutes):
```bash
python main.py monitor --duration 25
```

### View Dashboard

Open the analytics dashboard to view your statistics:
```bash
python main.py dashboard
```

### Export Reports

Export all data for the last 7 days:
```bash
python main.py export --days 7
```

Export specific data types:
```bash
python main.py export --type summary --days 30
python main.py export --type sessions --days 7
python main.py export --type events --days 14
```

### View Statistics

View quick statistics in the terminal:
```bash
python main.py stats --days 7
```

## Configuration

Edit `config.json` to customize:

### Camera Settings
```json
"camera": {
  "device_id": 0,        // Change if using external webcam
  "width": 640,
  "height": 480,
  "fps": 30
}
```

### Posture Detection
```json
"posture": {
  "update_interval_seconds": 5,
  "bad_posture_alert_threshold_minutes": 2,
  "shoulder_angle_threshold_degrees": 10,
  "neck_angle_threshold_degrees": 15
}
```

### Pomodoro Timer
```json
"pomodoro": {
  "enabled": true,
  "focus_duration_minutes": 25,
  "short_break_minutes": 5,
  "long_break_minutes": 15,
  "sessions_before_long_break": 4
}
```

### Notifications
```json
"notifications": {
  "posture_alerts": true,
  "break_reminders": true,
  "daily_summary": true
}
```

## Features

### Posture Monitoring
- Real-time posture scoring (0-100)
- Detects:
  - Uneven shoulders
  - Forward neck position
  - Head tilt
- Alerts after 2+ minutes of bad posture

### Focus Tracking
- Detects user presence
- Tracks phone distractions
- Monitors head orientation
- Categorizes time as:
  - **Focused**: Present and looking at screen
  - **Distracted**: Phone usage or looking away
  - **Away**: Not at desk

### Analytics
- Daily/weekly posture trends
- Focus vs distraction breakdown
- Hourly productivity patterns
- Focus streak tracking

### Alerts
- Desktop notifications for:
  - Bad posture warnings
  - Break reminders (Pomodoro)
  - Phone distractions
  - Session summaries

## Tips for Best Results

1. **Camera Positioning**
   - Position camera at eye level
   - Ensure good lighting
   - Keep background uncluttered

2. **Posture Setup**
   - Sit with back straight
   - Shoulders level and relaxed
   - Eyes level with top of monitor
   - Feet flat on floor

3. **Regular Breaks**
   - Enable Pomodoro timer
   - Take breaks every 25-30 minutes
   - Stretch during breaks

4. **Review Analytics**
   - Check dashboard weekly
   - Identify problematic hours
   - Track improvement over time

## Troubleshooting

### Camera not detected
```bash
# Test camera
python main.py test camera
```

### Models not downloading
- Ensure internet connection
- Models are downloaded automatically on first run
- Check `models/` directory

### No notifications appearing
- Check notification settings in Windows
- Verify `plyer` or `win10toast` installed correctly
- Test alerts: `python main.py test alerts`

### Dashboard not opening
```bash
# Check if tkinter is installed
python -c "import tkinter"
```

## Example Workflow

### Daily Routine
```bash
# Morning: Start monitoring
python main.py monitor --duration 120  # 2 hour session

# Afternoon: Check stats
python main.py stats --days 1

# Evening: View dashboard
python main.py dashboard

# Weekly: Export data
python main.py export --days 7
```

### Testing Components
```bash
# Test camera
python main.py test camera

# Test detection
python main.py test detection

# Test all components
python main.py test all
```

## Privacy

- All data stored locally in SQLite database
- No data transmitted to external servers
- Camera feed is processed in real-time, not recorded
- Delete `data/` folder to remove all tracking data

## Performance

### Recommended System Requirements
- CPU: Intel i5 or AMD Ryzen 5 (or better)
- RAM: 4GB minimum, 8GB recommended
- Webcam: 720p or higher
- OS: Windows 10/11, macOS, Linux

### Resource Usage
- CPU: ~10-20% (depends on model size)
- RAM: ~500MB-1GB
- GPU: Optional (CUDA-enabled GPU will improve performance)

## Advanced Usage

### Use Lighter Models (faster, less accurate)
Edit `config.json`:
```json
"model": {
  "pose_model": "yolov8n-pose.pt",    // nano (fastest)
  "object_model": "yolov8n.pt"
}
```

### Use Heavier Models (slower, more accurate)
```json
"model": {
  "pose_model": "yolov8m-pose.pt",    // medium
  "object_model": "yolov8m.pt"
}
```

### Custom Database Location
```bash
python main.py monitor --config custom_config.json
python main.py dashboard --db /path/to/custom.db
```

## Support

For issues or questions:
1. Check configuration in `config.json`
2. Run component tests
3. Check logs for error messages
4. Review troubleshooting section above

## Future Enhancements (Roadmap)

- [ ] Web-based dashboard
- [ ] Mobile app notifications
- [ ] Multi-user support
- [ ] Cloud sync (optional)
- [ ] Custom alert sounds
- [ ] Posture exercise suggestions
- [ ] Integration with calendar apps
- [ ] PDF report generation
- [ ] Team/organization features
