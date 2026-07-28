"""
PostureFocus - Smart Productivity Monitor
Main application entry point
"""

import argparse
import sys
import time
import logging
from pathlib import Path

from monitor_service import MonitorService
from dashboard import launch_dashboard
from export import ReportExporter
from database import Database

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main application entry point"""
    parser = argparse.ArgumentParser(
        description='PostureFocus - AI-powered posture and focus monitoring'
    )
    
    # Add subcommands
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Monitor command
    monitor_parser = subparsers.add_parser('monitor', help='Start monitoring session')
    monitor_parser.add_argument('--duration', type=int, 
                               help='Duration in minutes (default: infinite)')
    monitor_parser.add_argument('--config', type=str, default='config.json',
                               help='Path to configuration file')
    
    # Dashboard command
    dashboard_parser = subparsers.add_parser('dashboard', help='Open analytics dashboard')
    dashboard_parser.add_argument('--db', type=str, default='data/posturefocus.db',
                                 help='Path to database file')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export reports')
    export_parser.add_argument('--format', type=str, default='csv',
                              choices=['csv'], help='Export format')
    export_parser.add_argument('--days', type=int, default=7,
                              help='Number of days to export')
    export_parser.add_argument('--type', type=str, default='all',
                              choices=['all', 'summary', 'sessions', 'events'],
                              help='Type of data to export')
    export_parser.add_argument('--db', type=str, default='data/posturefocus.db',
                              help='Path to database file')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show statistics')
    stats_parser.add_argument('--days', type=int, default=7,
                             help='Number of days for statistics')
    stats_parser.add_argument('--db', type=str, default='data/posturefocus.db',
                             help='Path to database file')
    
    # Test command (for development)
    test_parser = subparsers.add_parser('test', help='Run component tests')
    test_parser.add_argument('component', type=str,
                            choices=['camera', 'detection', 'analysis', 'alerts', 'all'],
                            help='Component to test')
    
    # Debug command (live visualization)
    debug_parser = subparsers.add_parser('debug', help='Live debug/visualization mode')
    debug_parser.add_argument('--config', type=str, default='config.json',
                             help='Path to configuration file')
    
    args = parser.parse_args()
    
    # Handle commands
    if args.command == 'monitor':
        run_monitor(args)
    elif args.command == 'dashboard':
        run_dashboard(args)
    elif args.command == 'export':
        run_export(args)
    elif args.command == 'stats':
        show_stats(args)
    elif args.command == 'test':
        run_tests(args)
    elif args.command == 'debug':
        run_debug(args)
    else:
        parser.print_help()


def run_monitor(args):
    """Run monitoring service"""
    print("=" * 60)
    print("PostureFocus - Smart Productivity Monitor")
    print("=" * 60)
    print("\nStarting monitoring session...")
    print("Press Ctrl+C to stop\n")
    
    try:
        monitor = MonitorService(config_path=args.config)
        
        if not monitor.start():
            print("Failed to start monitoring service")
            return
        
        start_time = time.time()
        duration_seconds = args.duration * 60 if args.duration else None
        
        # Monitor loop
        while True:
            time.sleep(5)
            
            # Get current stats
            stats = monitor.get_current_stats()
            
            # Display stats
            print(f"\r[{stats['duration_minutes']} min] "
                  f"Posture: {stats['current_posture_score']:.0f}/100 | "
                  f"State: {stats['current_state']}", end='', flush=True)
            
            # Check duration limit
            if duration_seconds:
                elapsed = time.time() - start_time
                if elapsed >= duration_seconds:
                    print("\n\nDuration limit reached")
                    break
    
    except KeyboardInterrupt:
        print("\n\nStopping monitoring...")
    
    except Exception as e:
        logger.error(f"Error during monitoring: {e}")
    
    finally:
        monitor.stop()
        print("\nMonitoring session ended")
        
        # Show final stats
        stats = monitor.get_current_stats()
        print(f"\nFinal Statistics:")
        print(f"  Duration: {stats.get('duration_minutes', 0)} minutes")
        print(f"  Average Posture Score: {stats.get('current_posture_score', 0):.1f}/100")


def run_dashboard(args):
    """Launch analytics dashboard"""
    print("Launching PostureFocus Dashboard...")
    
    # Check if database exists
    if not Path(args.db).exists():
        print(f"Database not found: {args.db}")
        print("Start a monitoring session first to collect data.")
        return
    
    try:
        launch_dashboard(args.db)
    except Exception as e:
        logger.error(f"Error launching dashboard: {e}")


def run_export(args):
    """Export reports"""
    print("Exporting reports...")
    
    # Check if database exists
    if not Path(args.db).exists():
        print(f"Database not found: {args.db}")
        return
    
    try:
        db = Database(args.db)
        exporter = ReportExporter(db)
        
        if args.type == 'all':
            files = exporter.export_full_report(days=args.days)
            print("\nExported files:")
            for report_type, filepath in files.items():
                print(f"  {report_type}: {filepath}")
        
        elif args.type == 'summary':
            filepath = exporter.export_daily_summary_csv(days=args.days)
            print(f"\nExported to: {filepath}")
        
        elif args.type == 'sessions':
            filepath = exporter.export_sessions_csv(days=args.days)
            print(f"\nExported to: {filepath}")
        
        elif args.type == 'events':
            filepath = exporter.export_events_csv(days=args.days)
            print(f"\nExported to: {filepath}")
        
        print("\nExport completed successfully")
    
    except Exception as e:
        logger.error(f"Error exporting data: {e}")


def show_stats(args):
    """Show statistics"""
    # Check if database exists
    if not Path(args.db).exists():
        print(f"Database not found: {args.db}")
        return
    
    try:
        db = Database(args.db)
        stats = db.get_statistics(days=args.days)
        
        print("\n" + "=" * 60)
        print(f"PostureFocus Statistics (Last {args.days} days)")
        print("=" * 60)
        
        print(f"\nFocus & Productivity:")
        print(f"  Total Focus Time: {stats['total_focus_hours']:.1f} hours")
        print(f"  Total Distraction Time: {stats['total_distraction_hours']:.1f} hours")
        print(f"  Total Sessions: {stats['total_sessions']}")
        print(f"  Current Focus Streak: {stats['current_streak']} days")
        
        if stats['total_focus_hours'] + stats['total_distraction_hours'] > 0:
            focus_pct = (stats['total_focus_hours'] / 
                        (stats['total_focus_hours'] + stats['total_distraction_hours']) * 100)
            print(f"  Focus Percentage: {focus_pct:.1f}%")
        
        print(f"\nPosture Quality:")
        print(f"  Average Posture Score: {stats['average_posture_score']:.1f}/100")
        print(f"  Good Posture Time: {stats['good_posture_percentage']:.1f}%")
        
        print("\n" + "=" * 60)
    
    except Exception as e:
        logger.error(f"Error retrieving statistics: {e}")


def run_tests(args):
    """Run component tests"""
    print(f"Running {args.component} tests...\n")
    
    try:
        if args.component == 'camera' or args.component == 'all':
            print("Testing camera capture...")
            from capture import test_capture
            test_capture()
        
        if args.component == 'detection' or args.component == 'all':
            print("\nTesting detection system...")
            from detection import test_detection
            test_detection()
        
        if args.component == 'analysis' or args.component == 'all':
            print("\nTesting analysis system...")
            from analysis import test_analysis
            test_analysis()
        
        if args.component == 'alerts' or args.component == 'all':
            print("\nTesting alert system...")
            from alerts import test_alerts
            test_alerts()
    
    except Exception as e:
        logger.error(f"Error running tests: {e}")
def run_debug(args):
    """Run debug/visualization mode"""
    try:
        from debug_mode import DebugVisualizer
        visualizer = DebugVisualizer(config_path=args.config)
        visualizer.run()
    except Exception as e:
        logger.error(f"Error running debug mode: {e}")




if __name__ == "__main__":
    main()
