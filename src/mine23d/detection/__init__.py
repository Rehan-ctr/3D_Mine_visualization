"""
Mining Area Detection and Delineation Module (M02)

This module handles:
- Spatial contextual modeling for mining detection
- Automatic delineation of mining areas
- Illegal mining identification
- Machine learning-based detection algorithms
"""

from .mining_detector import MiningDetector
from .spatial_analyzer import SpatialAnalyzer
from .illegal_mining_detector import IllegalMiningDetector

__all__ = [
    "MiningDetector",
    "SpatialAnalyzer",
    "IllegalMiningDetector"
]

