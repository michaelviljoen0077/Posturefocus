"""
Database module for PostureFocus
Handles all data storage and retrieval operations
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import threading


class Database:
    """Database manager for PostureFocus application"""
    
    def __init__(self, db_path: str = "data/posturefocus.db"):
        """Initialize database connection"""
        self.db_path = db_path
        self._local = threading.local()
        
        # Ensure data directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database schema
        self._init_schema()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get thread-local database connection"""
        if not hasattr(self._local, 'connection'):
            self._local.connection = sqlite3.connect(
                self.db_path, 
                check_same_thread=False
            )
            self._local.connection.row_factory = sqlite3.Row
        return self._local.connection
    
    def _init_schema(self):
        """Create database tables if they don't exist"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Sessions table - tracks work sessions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP,
                total_duration_seconds INTEGER,
                focus_time_seconds INTEGER DEFAULT 0,
                distraction_time_seconds INTEGER DEFAULT 0,
                away_time_seconds INTEGER DEFAULT 0,
                average_posture_score REAL,
                focus_score REAL,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Posture logs table - detailed posture measurements
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS posture_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                timestamp TIMESTAMP NOT NULL,
                posture_score REAL NOT NULL,
                shoulder_angle REAL,
                neck_angle REAL,
                head_tilt REAL,
                confidence REAL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)
        
        # Events table - tracks distractions and alerts
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                timestamp TIMESTAMP NOT NULL,
                event_type VARCHAR(50) NOT NULL,
                event_subtype VARCHAR(50),
                duration_seconds INTEGER,
                details TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)
        
        # Daily summaries table - aggregated daily statistics
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE UNIQUE NOT NULL,
                total_focus_time_seconds INTEGER DEFAULT 0,
                total_distraction_time_seconds INTEGER DEFAULT 0,
                average_posture_score REAL,
                good_posture_percentage REAL,
                total_sessions INTEGER DEFAULT 0,
                phone_distractions INTEGER DEFAULT 0,
                looking_away_distractions INTEGER DEFAULT 0,
                posture_alerts INTEGER DEFAULT 0,
                focus_streak_days INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_start_time 
            ON sessions(start_time)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_posture_logs_session_timestamp 
            ON posture_logs(session_id, timestamp)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_session_timestamp 
            ON events(session_id, timestamp)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_daily_summaries_date 
            ON daily_summaries(date)
        """)
        
        conn.commit()
    
    # Session Management
    def create_session(self) -> int:
        """Create a new monitoring session"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sessions (start_time, is_active)
            VALUES (?, 1)
        """, (datetime.now(),))
        conn.commit()
        return cursor.lastrowid
    
    def end_session(self, session_id: int):
        """End an active monitoring session"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Get session start time
        cursor.execute("""
            SELECT start_time FROM sessions WHERE id = ?
        """, (session_id,))
        row = cursor.fetchone()
        if not row:
            return
        
        start_time = datetime.fromisoformat(row['start_time'])
        end_time = datetime.now()
        duration = int((end_time - start_time).total_seconds())
        
        # Calculate focus statistics
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN event_type = 'focus' THEN duration_seconds ELSE 0 END) as focus_time,
                SUM(CASE WHEN event_type = 'distraction' THEN duration_seconds ELSE 0 END) as distraction_time,
                SUM(CASE WHEN event_type = 'away' THEN duration_seconds ELSE 0 END) as away_time
            FROM events
            WHERE session_id = ?
        """, (session_id,))
        stats = cursor.fetchone()
        
        # Calculate average posture score
        cursor.execute("""
            SELECT AVG(posture_score) as avg_score
            FROM posture_logs
            WHERE session_id = ?
        """, (session_id,))
        posture_row = cursor.fetchone()
        avg_posture = posture_row['avg_score'] if posture_row['avg_score'] else 0
        
        # Calculate focus score
        focus_time = stats['focus_time'] or 0
        total_active = duration - (stats['away_time'] or 0)
        focus_score = (focus_time / total_active * 100) if total_active > 0 else 0
        
        # Update session
        cursor.execute("""
            UPDATE sessions
            SET end_time = ?,
                total_duration_seconds = ?,
                focus_time_seconds = ?,
                distraction_time_seconds = ?,
                away_time_seconds = ?,
                average_posture_score = ?,
                focus_score = ?,
                is_active = 0
            WHERE id = ?
        """, (end_time, duration, focus_time, stats['distraction_time'] or 0,
              stats['away_time'] or 0, avg_posture, focus_score, session_id))
        
        conn.commit()
        
        # Update daily summary
        self._update_daily_summary(end_time.date())
    
    def get_active_session(self) -> Optional[Dict]:
        """Get the currently active session"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM sessions
            WHERE is_active = 1
            ORDER BY start_time DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        return dict(row) if row else None
    
    # Posture Logging
    def log_posture(self, session_id: int, posture_score: float,
                   shoulder_angle: float, neck_angle: float,
                   head_tilt: float, confidence: float):
        """Log a posture measurement"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO posture_logs 
            (session_id, timestamp, posture_score, shoulder_angle, 
             neck_angle, head_tilt, confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (session_id, datetime.now(), posture_score, shoulder_angle,
              neck_angle, head_tilt, confidence))
        conn.commit()
    
    def get_posture_logs(self, session_id: int = None, 
                        start_time: datetime = None,
                        end_time: datetime = None) -> List[Dict]:
        """Get posture logs with optional filters"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM posture_logs WHERE 1=1"
        params = []
        
        if session_id:
            query += " AND session_id = ?"
            params.append(session_id)
        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time)
        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time)
        
        query += " ORDER BY timestamp"
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    # Event Logging
    def log_event(self, session_id: int, event_type: str,
                 event_subtype: str = None, duration_seconds: int = None,
                 details: str = None):
        """Log an event (focus, distraction, alert, etc.)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO events 
            (session_id, timestamp, event_type, event_subtype, 
             duration_seconds, details)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, datetime.now(), event_type, event_subtype,
              duration_seconds, details))
        conn.commit()
    
    def get_events(self, session_id: int = None,
                  event_type: str = None,
                  start_time: datetime = None,
                  end_time: datetime = None) -> List[Dict]:
        """Get events with optional filters"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM events WHERE 1=1"
        params = []
        
        if session_id:
            query += " AND session_id = ?"
            params.append(session_id)
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)
        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time)
        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time)
        
        query += " ORDER BY timestamp"
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    # Daily Summaries
    def _update_daily_summary(self, date):
        """Update or create daily summary for given date"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Get sessions for the day
        day_start = datetime.combine(date, datetime.min.time())
        day_end = datetime.combine(date, datetime.max.time())
        
        cursor.execute("""
            SELECT 
                COUNT(*) as session_count,
                SUM(focus_time_seconds) as total_focus,
                SUM(distraction_time_seconds) as total_distraction,
                AVG(average_posture_score) as avg_posture
            FROM sessions
            WHERE start_time >= ? AND start_time <= ?
                AND is_active = 0
        """, (day_start, day_end))
        
        stats = cursor.fetchone()
        
        # Get event counts
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN event_subtype = 'phone' THEN 1 ELSE 0 END) as phone_count,
                SUM(CASE WHEN event_subtype = 'looking_away' THEN 1 ELSE 0 END) as looking_away_count,
                SUM(CASE WHEN event_type = 'alert' AND event_subtype = 'posture' THEN 1 ELSE 0 END) as posture_alert_count
            FROM events
            WHERE timestamp >= ? AND timestamp <= ?
        """, (day_start, day_end))
        
        events = cursor.fetchone()
        
        # Calculate good posture percentage
        cursor.execute("""
            SELECT 
                COUNT(*) as total_logs,
                SUM(CASE WHEN posture_score >= 70 THEN 1 ELSE 0 END) as good_logs
            FROM posture_logs
            WHERE timestamp >= ? AND timestamp <= ?
        """, (day_start, day_end))
        
        posture = cursor.fetchone()
        good_posture_pct = 0
        if posture['total_logs'] > 0:
            good_posture_pct = (posture['good_logs'] / posture['total_logs']) * 100
        
        # Calculate focus streak
        streak = self._calculate_focus_streak(date)
        
        # Insert or update daily summary
        cursor.execute("""
            INSERT INTO daily_summaries 
            (date, total_focus_time_seconds, total_distraction_time_seconds,
             average_posture_score, good_posture_percentage, total_sessions,
             phone_distractions, looking_away_distractions, posture_alerts,
             focus_streak_days, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                total_focus_time_seconds = excluded.total_focus_time_seconds,
                total_distraction_time_seconds = excluded.total_distraction_time_seconds,
                average_posture_score = excluded.average_posture_score,
                good_posture_percentage = excluded.good_posture_percentage,
                total_sessions = excluded.total_sessions,
                phone_distractions = excluded.phone_distractions,
                looking_away_distractions = excluded.looking_away_distractions,
                posture_alerts = excluded.posture_alerts,
                focus_streak_days = excluded.focus_streak_days,
                updated_at = excluded.updated_at
        """, (date, stats['total_focus'] or 0, stats['total_distraction'] or 0,
              stats['avg_posture'] or 0, good_posture_pct, stats['session_count'] or 0,
              events['phone_count'] or 0, events['looking_away_count'] or 0,
              events['posture_alert_count'] or 0, streak, datetime.now()))
        
        conn.commit()
    
    def _calculate_focus_streak(self, end_date) -> int:
        """Calculate consecutive days with good focus (>70% focus score)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        streak = 0
        current_date = end_date
        
        for _ in range(365):  # Check up to 1 year back
            day_start = datetime.combine(current_date, datetime.min.time())
            day_end = datetime.combine(current_date, datetime.max.time())
            
            cursor.execute("""
                SELECT AVG(focus_score) as avg_focus
                FROM sessions
                WHERE start_time >= ? AND start_time <= ?
                    AND is_active = 0
            """, (day_start, day_end))
            
            result = cursor.fetchone()
            if result and result['avg_focus'] and result['avg_focus'] >= 70:
                streak += 1
                current_date -= timedelta(days=1)
            else:
                break
        
        return streak
    
    def get_daily_summary(self, date) -> Optional[Dict]:
        """Get daily summary for a specific date"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM daily_summaries
            WHERE date = ?
        """, (date,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_date_range_summaries(self, start_date, end_date) -> List[Dict]:
        """Get daily summaries for a date range"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM daily_summaries
            WHERE date >= ? AND date <= ?
            ORDER BY date
        """, (start_date, end_date))
        return [dict(row) for row in cursor.fetchall()]
    
    # Analytics Queries
    def get_hourly_focus_pattern(self, days: int = 7) -> List[Tuple[int, float]]:
        """Get focus patterns by hour of day over the last N days"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        start_date = datetime.now() - timedelta(days=days)
        
        cursor.execute("""
            SELECT 
                CAST(strftime('%H', timestamp) AS INTEGER) as hour,
                AVG(CASE WHEN event_type = 'focus' THEN 100 ELSE 0 END) as focus_percentage
            FROM events
            WHERE timestamp >= ?
            GROUP BY hour
            ORDER BY hour
        """, (start_date,))
        
        return [(row['hour'], row['focus_percentage']) for row in cursor.fetchall()]
    
    def get_statistics(self, days: int = 7) -> Dict:
        """Get comprehensive statistics for the last N days"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        summaries = self.get_date_range_summaries(start_date, end_date)
        
        if not summaries:
            return {
                'total_focus_hours': 0,
                'total_distraction_hours': 0,
                'average_posture_score': 0,
                'good_posture_percentage': 0,
                'total_sessions': 0,
                'current_streak': 0
            }
        
        total_focus = sum(s['total_focus_time_seconds'] for s in summaries)
        total_distraction = sum(s['total_distraction_time_seconds'] for s in summaries)
        avg_posture = sum(s['average_posture_score'] for s in summaries) / len(summaries)
        avg_good_posture = sum(s['good_posture_percentage'] for s in summaries) / len(summaries)
        total_sessions = sum(s['total_sessions'] for s in summaries)
        current_streak = summaries[-1]['focus_streak_days'] if summaries else 0
        
        return {
            'total_focus_hours': total_focus / 3600,
            'total_distraction_hours': total_distraction / 3600,
            'average_posture_score': avg_posture,
            'good_posture_percentage': avg_good_posture,
            'total_sessions': total_sessions,
            'current_streak': current_streak
        }
    
    def close(self):
        """Close database connection"""
        if hasattr(self._local, 'connection'):
            self._local.connection.close()
