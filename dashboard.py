"""
Dashboard module for PostureFocus
Provides GUI for viewing analytics and statistics
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import logging
from typing import Optional
from database import Database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DashboardWindow:
    """Main dashboard window for PostureFocus"""
    
    def __init__(self, db: Database):
        """
        Initialize dashboard window
        
        Args:
            db: Database instance
        """
        self.db = db
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("PostureFocus - Dashboard")
        self.root.geometry("1200x800")
        
        # Configure style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Create UI
        self._create_menu()
        self._create_widgets()
        
        # Load data
        self.refresh_data()
    
    def _create_menu(self):
        """Create menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Refresh", command=self.refresh_data)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Last 7 Days", command=lambda: self.set_date_range(7))
        view_menu.add_command(label="Last 30 Days", command=lambda: self.set_date_range(30))
        view_menu.add_command(label="Today", command=lambda: self.set_date_range(1))
    
    def _create_widgets(self):
        """Create all widgets"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tabs
        self.overview_tab = ttk.Frame(self.notebook)
        self.posture_tab = ttk.Frame(self.notebook)
        self.focus_tab = ttk.Frame(self.notebook)
        self.stats_tab = ttk.Frame(self.notebook)
        
        self.notebook.add(self.overview_tab, text="Overview")
        self.notebook.add(self.posture_tab, text="Posture")
        self.notebook.add(self.focus_tab, text="Focus")
        self.notebook.add(self.stats_tab, text="Statistics")
        
        # Create tab content
        self._create_overview_tab()
        self._create_posture_tab()
        self._create_focus_tab()
        self._create_stats_tab()
    
    def _create_overview_tab(self):
        """Create overview tab content"""
        # Header
        header_frame = ttk.Frame(self.overview_tab)
        header_frame.pack(fill=tk.X, padx=20, pady=20)
        
        title = ttk.Label(header_frame, text="PostureFocus Dashboard", 
                         font=("Arial", 24, "bold"))
        title.pack()
        
        # Stats cards
        cards_frame = ttk.Frame(self.overview_tab)
        cards_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Create stat cards
        self.focus_hours_label = self._create_stat_card(
            cards_frame, "Focus Hours", "0.0", 0, 0
        )
        self.posture_score_label = self._create_stat_card(
            cards_frame, "Avg Posture", "0", 0, 1
        )
        self.sessions_label = self._create_stat_card(
            cards_frame, "Sessions", "0", 0, 2
        )
        self.streak_label = self._create_stat_card(
            cards_frame, "Focus Streak", "0 days", 0, 3
        )
        
        # Charts frame
        charts_frame = ttk.Frame(self.overview_tab)
        charts_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Create figure for charts
        self.overview_figure = Figure(figsize=(10, 5), dpi=100)
        self.overview_canvas = FigureCanvasTkAgg(self.overview_figure, charts_frame)
        self.overview_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def _create_stat_card(self, parent, title, value, row, col):
        """Create a statistics card widget"""
        card = ttk.Frame(parent, relief=tk.RAISED, borderwidth=2)
        card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        
        parent.columnconfigure(col, weight=1)
        
        title_label = ttk.Label(card, text=title, font=("Arial", 12))
        title_label.pack(pady=(10, 5))
        
        value_label = ttk.Label(card, text=value, font=("Arial", 20, "bold"))
        value_label.pack(pady=(5, 10))
        
        return value_label
    
    def _create_posture_tab(self):
        """Create posture analysis tab"""
        # Title
        title = ttk.Label(self.posture_tab, text="Posture Analysis", 
                         font=("Arial", 18, "bold"))
        title.pack(pady=20)
        
        # Charts
        self.posture_figure = Figure(figsize=(10, 6), dpi=100)
        self.posture_canvas = FigureCanvasTkAgg(self.posture_figure, self.posture_tab)
        self.posture_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    def _create_focus_tab(self):
        """Create focus analysis tab"""
        # Title
        title = ttk.Label(self.focus_tab, text="Focus Analysis", 
                         font=("Arial", 18, "bold"))
        title.pack(pady=20)
        
        # Charts
        self.focus_figure = Figure(figsize=(10, 6), dpi=100)
        self.focus_canvas = FigureCanvasTkAgg(self.focus_figure, self.focus_tab)
        self.focus_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    def _create_stats_tab(self):
        """Create detailed statistics tab"""
        # Title
        title = ttk.Label(self.stats_tab, text="Detailed Statistics", 
                         font=("Arial", 18, "bold"))
        title.pack(pady=20)
        
        # Create treeview for detailed data
        columns = ("Date", "Sessions", "Focus Time", "Posture Score", "Distractions")
        self.stats_tree = ttk.Treeview(self.stats_tab, columns=columns, show="headings")
        
        for col in columns:
            self.stats_tree.heading(col, text=col)
            self.stats_tree.column(col, width=150, anchor=tk.CENTER)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(self.stats_tab, orient=tk.VERTICAL, 
                                 command=self.stats_tree.yview)
        self.stats_tree.configure(yscrollcommand=scrollbar.set)
        
        self.stats_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)
    
    def refresh_data(self, days: int = 7):
        """
        Refresh dashboard data
        
        Args:
            days: Number of days to display
        """
        try:
            # Get statistics
            stats = self.db.get_statistics(days=days)
            
            # Update stat cards
            self.focus_hours_label.config(text=f"{stats['total_focus_hours']:.1f}h")
            self.posture_score_label.config(text=f"{stats['average_posture_score']:.0f}/100")
            self.sessions_label.config(text=str(stats['total_sessions']))
            self.streak_label.config(text=f"{stats['current_streak']} days")
            
            # Get daily summaries
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days-1)
            summaries = self.db.get_date_range_summaries(start_date, end_date)
            
            # Update charts
            self._update_overview_charts(summaries)
            self._update_posture_charts(summaries)
            self._update_focus_charts(summaries)
            self._update_stats_table(summaries)
            
            logger.info(f"Dashboard refreshed with {days} days of data")
        
        except Exception as e:
            logger.error(f"Error refreshing dashboard: {e}")
    
    def _update_overview_charts(self, summaries):
        """Update overview tab charts"""
        self.overview_figure.clear()
        
        if not summaries:
            return
        
        # Extract data
        dates = [s['date'] for s in summaries]
        focus_hours = [s['total_focus_time_seconds'] / 3600 for s in summaries]
        posture_scores = [s['average_posture_score'] for s in summaries]
        
        # Create subplots
        ax1 = self.overview_figure.add_subplot(121)
        ax2 = self.overview_figure.add_subplot(122)
        
        # Focus time chart
        ax1.bar(dates, focus_hours, color='#4CAF50')
        ax1.set_title('Daily Focus Time')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Hours')
        ax1.tick_params(axis='x', rotation=45)
        
        # Posture score chart
        ax2.plot(dates, posture_scores, marker='o', color='#2196F3', linewidth=2)
        ax2.axhline(y=70, color='r', linestyle='--', label='Target (70)')
        ax2.set_title('Daily Posture Score')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Score')
        ax2.tick_params(axis='x', rotation=45)
        ax2.legend()
        
        self.overview_figure.tight_layout()
        self.overview_canvas.draw()
    
    def _update_posture_charts(self, summaries):
        """Update posture tab charts"""
        self.posture_figure.clear()
        
        if not summaries:
            return
        
        dates = [s['date'] for s in summaries]
        posture_scores = [s['average_posture_score'] for s in summaries]
        good_posture_pct = [s['good_posture_percentage'] for s in summaries]
        posture_alerts = [s['posture_alerts'] for s in summaries]
        
        # Create subplots
        ax1 = self.posture_figure.add_subplot(221)
        ax2 = self.posture_figure.add_subplot(222)
        ax3 = self.posture_figure.add_subplot(212)
        
        # Average posture score
        ax1.plot(dates, posture_scores, marker='o', color='#2196F3', linewidth=2)
        ax1.axhline(y=70, color='g', linestyle='--', alpha=0.5)
        ax1.set_title('Average Posture Score')
        ax1.set_ylabel('Score')
        ax1.tick_params(axis='x', rotation=45)
        ax1.grid(True, alpha=0.3)
        
        # Good posture percentage
        ax2.bar(dates, good_posture_pct, color='#4CAF50')
        ax2.set_title('Good Posture %')
        ax2.set_ylabel('Percentage')
        ax2.tick_params(axis='x', rotation=45)
        ax2.grid(True, alpha=0.3)
        
        # Posture alerts
        ax3.bar(dates, posture_alerts, color='#FF5722')
        ax3.set_title('Posture Alerts per Day')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Alerts')
        ax3.tick_params(axis='x', rotation=45)
        ax3.grid(True, alpha=0.3)
        
        self.posture_figure.tight_layout()
        self.posture_canvas.draw()
    
    def _update_focus_charts(self, summaries):
        """Update focus tab charts"""
        self.focus_figure.clear()
        
        if not summaries:
            return
        
        dates = [s['date'] for s in summaries]
        focus_time = [s['total_focus_time_seconds'] / 3600 for s in summaries]
        distraction_time = [s['total_distraction_time_seconds'] / 3600 for s in summaries]
        phone_distractions = [s['phone_distractions'] for s in summaries]
        looking_away = [s['looking_away_distractions'] for s in summaries]
        
        # Create subplots
        ax1 = self.focus_figure.add_subplot(221)
        ax2 = self.focus_figure.add_subplot(222)
        ax3 = self.focus_figure.add_subplot(212)
        
        # Focus vs Distraction time
        x = range(len(dates))
        width = 0.35
        ax1.bar([i - width/2 for i in x], focus_time, width, label='Focus', color='#4CAF50')
        ax1.bar([i + width/2 for i in x], distraction_time, width, label='Distraction', color='#FF5722')
        ax1.set_title('Focus vs Distraction Time')
        ax1.set_ylabel('Hours')
        ax1.set_xticks(x)
        ax1.set_xticklabels(dates, rotation=45)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Focus percentage pie chart (latest day)
        if focus_time and distraction_time:
            latest_focus = focus_time[-1]
            latest_distraction = distraction_time[-1]
            if latest_focus + latest_distraction > 0:
                ax2.pie([latest_focus, latest_distraction], 
                       labels=['Focus', 'Distraction'],
                       autopct='%1.1f%%',
                       colors=['#4CAF50', '#FF5722'])
                ax2.set_title(f'Latest Day Focus Split')
        
        # Distraction types
        ax3.plot(dates, phone_distractions, marker='o', label='Phone', color='#FF9800', linewidth=2)
        ax3.plot(dates, looking_away, marker='s', label='Looking Away', color='#9C27B0', linewidth=2)
        ax3.set_title('Distractions by Type')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Count')
        ax3.tick_params(axis='x', rotation=45)
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        self.focus_figure.tight_layout()
        self.focus_canvas.draw()
    
    def _update_stats_table(self, summaries):
        """Update statistics table"""
        # Clear existing items
        for item in self.stats_tree.get_children():
            self.stats_tree.delete(item)
        
        # Add new items
        for summary in summaries:
            focus_hours = summary['total_focus_time_seconds'] / 3600
            total_distractions = (summary['phone_distractions'] + 
                                summary['looking_away_distractions'])
            
            self.stats_tree.insert('', tk.END, values=(
                summary['date'],
                summary['total_sessions'],
                f"{focus_hours:.1f}h",
                f"{summary['average_posture_score']:.0f}/100",
                total_distractions
            ))
    
    def set_date_range(self, days: int):
        """Set date range for dashboard"""
        self.refresh_data(days=days)
    
    def run(self):
        """Run the dashboard"""
        self.root.mainloop()


def launch_dashboard(db_path: str = "data/posturefocus.db"):
    """
    Launch the dashboard window
    
    Args:
        db_path: Path to database file
    """
    db = Database(db_path)
    dashboard = DashboardWindow(db)
    dashboard.run()


if __name__ == "__main__":
    launch_dashboard()
