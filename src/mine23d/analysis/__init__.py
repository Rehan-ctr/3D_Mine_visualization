"""
Depth, Volume, and Analysis Module (M03)

This module handles:
- Mining depth estimation using multi-temporal DEM/Stereo imagery
- Volume calculation using Simpson's method
- 3D visualization capabilities
- Spatial analysis and statistics
"""

from .volume_calculator import VolumeCalculator
from .depth_estimator import DepthEstimator
from .spatial_analyzer import SpatialAnalyzer

__all__ = [
    "VolumeCalculator",
    "DepthEstimator",
    "SpatialAnalyzer"
]

