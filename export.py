"""
Export module for PostureFocus
Exports reports in CSV and other formats
"""

import csv
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from database import Database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReportExporter:
    """Exports PostureFocus data to various formats"""
    
    def __init__(self, db: Database, export_dir: str = "exports"):
        """
        Initialize report exporter
        
        Args:
            db: Database instance
            export_dir: Directory for exported files
        """
        self.db = db
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(exist_ok=True)
    
    def export_daily_summary_csv(self, days: int = 7, 
                                 filename: Optional[str] = None) -> str:
        """
        Export daily summaries to CSV
        
        Args:
            days: Number of days to export
            filename: Custom filename (optional)
            
        Returns:
            Path to exported file
        """
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days-1)
        
        summaries = self.db.get_date_range_summaries(start_date, end_date)
        
        if not filename:
            filename = f"daily_summary_{start_date}_{end_date}.csv"
        
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', newline='') as csvfile:
            fieldnames = [
                'Date', 'Total Sessions', 'Focus Time (hours)', 
                'Distraction Time (hours)', 'Average Posture Score',
                'Good Posture %', 'Phone Distractions', 
                'Looking Away Distractions', 'Posture Alerts', 'Focus Streak'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for summary in summaries:
                writer.writerow({
                    'Date': summary['date'],
                    'Total Sessions': summary['total_sessions'],
                    'Focus Time (hours)': round(summary['total_focus_time_seconds'] / 3600, 2),
                    'Distraction Time (hours)': round(summary['total_distraction_time_seconds'] / 3600, 2),
                    'Average Posture Score': round(summary['average_posture_score'], 1),
                    'Good Posture %': round(summary['good_posture_percentage'], 1),
                    'Phone Distractions': summary['phone_distractions'],
                    'Looking Away Distractions': summary['looking_away_distractions'],
                    'Posture Alerts': summary['posture_alerts'],
                    'Focus Streak': summary['focus_streak_days']
                })
        
        logger.info(f"Exported daily summary to {filepath}")
        return str(filepath)
    
    def export_sessions_csv(self, days: int = 7,
                           filename: Optional[str] = None) -> str:
        """
        Export session details to CSV
        
        Args:
            days: Number of days to export
            filename: Custom filename (optional)
            
        Returns:
            Path to exported file
        """
        if not filename:
            filename = f"sessions_{datetime.now().strftime('%Y%m%d')}.csv"
        
        filepath = self.export_dir / filename
        
        # Get sessions from database
        start_date = datetime.now() - timedelta(days=days)
        
        with open(filepath, 'w', newline='') as csvfile:
            fieldnames = [
                'Session ID', 'Start Time', 'End Time', 'Duration (minutes)',
                'Focus Time (minutes)', 'Distraction Time (minutes)',
                'Away Time (minutes)', 'Average Posture Score', 'Focus Score'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            # Query database for sessions
            # This is a simplified version - you may need to add a method to Database class
            conn = self.db._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM sessions
                WHERE start_time >= ? AND is_active = 0
                ORDER BY start_time DESC
            """, (start_date,))
            
            for row in cursor.fetchall():
                writer.writerow({
                    'Session ID': row['id'],
                    'Start Time': row['start_time'],
                    'End Time': row['end_time'],
                    'Duration (minutes)': round(row['total_duration_seconds'] / 60, 1) if row['total_duration_seconds'] else 0,
                    'Focus Time (minutes)': round(row['focus_time_seconds'] / 60, 1) if row['focus_time_seconds'] else 0,
                    'Distraction Time (minutes)': round(row['distraction_time_seconds'] / 60, 1) if row['distraction_time_seconds'] else 0,
                    'Away Time (minutes)': round(row['away_time_seconds'] / 60, 1) if row['away_time_seconds'] else 0,
                    'Average Posture Score': round(row['average_posture_score'], 1) if row['average_posture_score'] else 0,
                    'Focus Score': round(row['focus_score'], 1) if row['focus_score'] else 0
                })
        
        logger.info(f"Exported sessions to {filepath}")
        return str(filepath)
    
    def export_posture_logs_csv(self, session_id: int,
                               filename: Optional[str] = None) -> str:
        """
        Export posture logs for a specific session
        
        Args:
            session_id: Session ID
            filename: Custom filename (optional)
            
        Returns:
            Path to exported file
        """
        logs = self.db.get_posture_logs(session_id=session_id)
        
        if not filename:
            filename = f"posture_logs_session_{session_id}.csv"
        
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', newline='') as csvfile:
            fieldnames = [
                'Timestamp', 'Posture Score', 'Shoulder Angle',
                'Neck Angle', 'Head Tilt', 'Confidence'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for log in logs:
                writer.writerow({
                    'Timestamp': log['timestamp'],
                    'Posture Score': round(log['posture_score'], 1),
                    'Shoulder Angle': round(log['shoulder_angle'], 1) if log['shoulder_angle'] else 'N/A',
                    'Neck Angle': round(log['neck_angle'], 1) if log['neck_angle'] else 'N/A',
                    'Head Tilt': round(log['head_tilt'], 1) if log['head_tilt'] else 'N/A',
                    'Confidence': round(log['confidence'], 2)
                })
        
        logger.info(f"Exported posture logs to {filepath}")
        return str(filepath)
    
    def export_events_csv(self, days: int = 7,
                         filename: Optional[str] = None) -> str:
        """
        Export events to CSV
        
        Args:
            days: Number of days to export
            filename: Custom filename (optional)
            
        Returns:
            Path to exported file
        """
        start_date = datetime.now() - timedelta(days=days)
        events = self.db.get_events(start_time=start_date)
        
        if not filename:
            filename = f"events_{datetime.now().strftime('%Y%m%d')}.csv"
        
        filepath = self.export_dir / filename
        
        with open(filepath, 'w', newline='') as csvfile:
            fieldnames = [
                'Session ID', 'Timestamp', 'Event Type', 
                'Event Subtype', 'Duration (seconds)', 'Details'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for event in events:
                writer.writerow({
                    'Session ID': event['session_id'],
                    'Timestamp': event['timestamp'],
                    'Event Type': event['event_type'],
                    'Event Subtype': event['event_subtype'] or 'N/A',
                    'Duration (seconds)': event['duration_seconds'] or 0,
                    'Details': event['details'] or ''
                })
        
        logger.info(f"Exported events to {filepath}")
        return str(filepath)
    
    def export_full_report(self, days: int = 7) -> dict:
        """
        Export full report (all data types)
        
        Args:
            days: Number of days to export
            
        Returns:
            Dictionary with paths to all exported files
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        files = {
            'daily_summary': self.export_daily_summary_csv(
                days, f"daily_summary_{timestamp}.csv"
            ),
            'sessions': self.export_sessions_csv(
                days, f"sessions_{timestamp}.csv"
            ),
            'events': self.export_events_csv(
                days, f"events_{timestamp}.csv"
            )
        }
        
        logger.info(f"Exported full report: {files}")
        return files


def test_export():
    """Test export functionality"""
    print("Testing export module...")
    
    db = Database("data/posturefocus.db")
    exporter = ReportExporter(db)
    
    print("\n1. Exporting daily summary...")
    summary_file = exporter.export_daily_summary_csv(days=7)
    print(f"   Exported to: {summary_file}")
    
    print("\n2. Exporting sessions...")
    sessions_file = exporter.export_sessions_csv(days=7)
    print(f"   Exported to: {sessions_file}")
    
    print("\n3. Exporting events...")
    events_file = exporter.export_events_csv(days=7)
    print(f"   Exported to: {events_file}")
    
    print("\n4. Exporting full report...")
    files = exporter.export_full_report(days=7)
    for report_type, filepath in files.items():
        print(f"   {report_type}: {filepath}")
    
    print("\nExport test completed")


if __name__ == "__main__":
    test_export()
