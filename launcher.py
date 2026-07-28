"""
Simple GUI launcher for PostureFocus
"""

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
from pathlib import Path


class LauncherWindow:
    """Simple launcher window for PostureFocus"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PostureFocus Launcher")
        self.root.geometry("400x500")
        self.root.resizable(False, False)
        
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        
        self.create_widgets()
    
    def create_widgets(self):
        """Create launcher widgets"""
        # Header
        header = tk.Frame(self.root, bg="#2196F3", height=80)
        header.pack(fill=tk.X)
        
        title = tk.Label(header, text="PostureFocus", 
                        font=("Arial", 24, "bold"),
                        bg="#2196F3", fg="white")
        title.pack(pady=20)
        
        # Main content
        content = tk.Frame(self.root, padx=20, pady=20)
        content.pack(fill=tk.BOTH, expand=True)
        
        subtitle = tk.Label(content, text="Smart Productivity Monitor",
                           font=("Arial", 12), fg="#666")
        subtitle.pack(pady=(0, 20))
        
        # Buttons
        btn_style = {
            'font': ('Arial', 11),
            'width': 30,
            'height': 2
        }
        
        tk.Button(content, text="🎯 Start Monitoring (Infinite)",
                 command=self.start_monitor_infinite,
                 bg="#4CAF50", fg="white", **btn_style).pack(pady=5)
        
        tk.Button(content, text="⏱️ Start Monitoring (25 min)",
                 command=self.start_monitor_pomodoro,
                 bg="#FF9800", fg="white", **btn_style).pack(pady=5)
        
        tk.Button(content, text="📊 Open Dashboard",
                 command=self.open_dashboard,
                 bg="#2196F3", fg="white", **btn_style).pack(pady=5)
        
        tk.Button(content, text="📈 View Statistics",
                 command=self.view_stats,
                 bg="#9C27B0", fg="white", **btn_style).pack(pady=5)
        
        tk.Button(content, text="💾 Export Reports",
                 command=self.export_reports,
                 bg="#607D8B", fg="white", **btn_style).pack(pady=5)
        
        tk.Button(content, text="🔧 Test Camera",
                 command=self.test_camera,
                 bg="#795548", fg="white", **btn_style).pack(pady=5)
        
        tk.Button(content, text="🐛 Debug Mode (Live View)",
                 command=self.debug_mode,
                 bg="#F44336", fg="white", **btn_style).pack(pady=5)
        
        # Footer
        footer = tk.Frame(self.root)
        footer.pack(side=tk.BOTTOM, pady=10)
        
        tk.Label(footer, text="Press Ctrl+C in terminal to stop monitoring",
                font=("Arial", 9), fg="#999").pack()
    
    def run_command(self, args):
        """Run a command"""
        try:
            subprocess.Popen([sys.executable, "main.py"] + args)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to run command: {e}")
    
    def start_monitor_infinite(self):
        """Start infinite monitoring"""
        self.run_command(["monitor"])
        messagebox.showinfo("Monitoring Started", 
                          "Monitoring session started!\nPress Ctrl+C in terminal to stop.")
    
    def start_monitor_pomodoro(self):
        """Start 25-minute monitoring"""
        self.run_command(["monitor", "--duration", "25"])
        messagebox.showinfo("Pomodoro Started", 
                          "25-minute monitoring session started!")
    
    def open_dashboard(self):
        """Open dashboard"""
        # Check if database exists
        if not Path("data/posturefocus.db").exists():
            messagebox.showwarning("No Data", 
                                  "No data available yet.\nStart a monitoring session first!")
            return
        
        self.run_command(["dashboard"])
    
    def view_stats(self):
        """View statistics"""
        if not Path("data/posturefocus.db").exists():
            messagebox.showwarning("No Data", 
                                  "No data available yet.\nStart a monitoring session first!")
            return
        
        self.run_command(["stats", "--days", "7"])
    
    def export_reports(self):
        """Export reports"""
        if not Path("data/posturefocus.db").exists():
            messagebox.showwarning("No Data", 
                                  "No data available yet.\nStart a monitoring session first!")
            return
        
        self.run_command(["export", "--days", "7"])
        messagebox.showinfo("Export", "Reports are being exported to 'exports/' folder")
    
    def test_camera(self):
        """Test camera"""
        self.run_command(["test", "camera"])
        messagebox.showinfo("Camera Test", "Camera test started in new window")
    
    def debug_mode(self):
        """Start debug mode"""
        self.run_command(["debug"])
        messagebox.showinfo("Debug Mode", 
                          "Debug mode started!\n\n" +
                          "You'll see live camera feed with:\n" +
                          "• Pose skeleton overlay\n" +
                          "• Real-time posture scores\n" +
                          "• Focus state detection\n" +
                          "• Phone detection\n\n" +
                          "Controls:\n" +
                          "  'q' - Quit\n" +
                          "  's' - Screenshot\n" +
                          "  'p' - Pause/Resume")
    
    def run(self):
        """Run the launcher"""
        self.root.mainloop()


if __name__ == "__main__":
    launcher = LauncherWindow()
    launcher.run()
