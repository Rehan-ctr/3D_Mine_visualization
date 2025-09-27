"""
Web Interface and Reporting Module (M04)

This module handles:
- Interactive web-based mapping platform
- Report generation and templates
- Web-based 3D visualization
- User interface components
"""

from .web_app import WebApp
from .map_interface import MapInterface
from .report_generator import ReportGenerator

__all__ = [
    "WebApp",
    "MapInterface",
    "ReportGenerator"
]

