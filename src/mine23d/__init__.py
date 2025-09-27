"""
Open Crust Mining Activity Detection and 3D Visualization Tool

A comprehensive geospatial analysis system for detecting, analyzing,
and visualizing open crust mining activities using satellite imagery and DEM data.
"""

__version__ = "1.0.0-alpha"
__author__ = "Mining Detection Team"
__email__ = "team@mine23d.com"

# NOTE:
# Avoid importing heavy submodules at package import time to keep
# lightweight operations (like CLI --help/--version) fast and dependency-free.

__all__ = [
    "__version__",
]
