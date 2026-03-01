#!/usr/bin/env python3
"""
Wi-Fi Coverage Planner - Main Entry Point

This application allows users to:
- Load floor plan images (PNG/JPG)
- Draw walls with different materials
- Place Wi-Fi access points
- Calculate and visualize coverage heatmap
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    """Main application entry point."""
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("UNG")
    app.setOrganizationName("UNG")
    
    # Set application style
    app.setStyle("Fusion")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Run application
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
