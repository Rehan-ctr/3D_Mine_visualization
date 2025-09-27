"""
Boundary Layer Processing Module

Handles boundary layer data processing and standardization
for Indian district/block layers and other administrative boundaries.
"""

import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
import json

logger = logging.getLogger(__name__)


class BoundaryProcessor:
    """
    Processes and standardizes boundary layer data.
    """
    
    def __init__(self, data_dir: str = "data/boundaries"):
        """
        Initialize the boundary processor.
        
        Args:
            data_dir: Directory to store boundary data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
    def load_boundary_data(self, file_path: str) -> gpd.GeoDataFrame:
        """
        Load boundary data from various formats.
        
        Args:
            file_path: Path to boundary file (Shapefile, GeoJSON, KML)
            
        Returns:
            GeoDataFrame with boundary data
        """
        try:
            gdf = gpd.read_file(file_path)
            logger.info(f"Loaded boundary data: {len(gdf)} features")
            return gdf
            
        except Exception as e:
            logger.error(f"Error loading boundary data: {e}")
            return gpd.GeoDataFrame()
    
    def standardize_boundaries(self, 
                              gdf: gpd.GeoDataFrame,
                              target_crs: str = "EPSG:4326") -> gpd.GeoDataFrame:
        """
        Standardize boundary data format and CRS.
        
        Args:
            gdf: Input GeoDataFrame
            target_crs: Target coordinate reference system
            
        Returns:
            Standardized GeoDataFrame
        """
        try:
            # Reproject to target CRS if needed
            if gdf.crs != target_crs:
                gdf = gdf.to_crs(target_crs)
            
            # Ensure geometry is valid
            gdf['geometry'] = gdf['geometry'].buffer(0)
            
            # Add standard columns if missing
            if 'name' not in gdf.columns:
                gdf['name'] = gdf.index.astype(str)
            
            if 'area_km2' not in gdf.columns:
                gdf['area_km2'] = gdf.geometry.area / 1e6
            
            logger.info(f"Standardized boundary data: {len(gdf)} features")
            return gdf
            
        except Exception as e:
            logger.error(f"Error standardizing boundaries: {e}")
            return gdf
    
    def filter_by_bounds(self, 
                        gdf: gpd.GeoDataFrame,
                        bounds: Tuple[float, float, float, float]) -> gpd.GeoDataFrame:
        """
        Filter boundaries by bounding box.
        
        Args:
            gdf: Input GeoDataFrame
            bounds: Bounding box (minx, miny, maxx, maxy)
            
        Returns:
            Filtered GeoDataFrame
        """
        try:
            minx, miny, maxx, maxy = bounds
            
            # Create bounding box polygon
            bbox = Polygon([(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy)])
            
            # Filter geometries that intersect with bounding box
            mask = gdf.geometry.intersects(bbox)
            filtered_gdf = gdf[mask].copy()
            
            logger.info(f"Filtered to {len(filtered_gdf)} features within bounds")
            return filtered_gdf
            
        except Exception as e:
            logger.error(f"Error filtering by bounds: {e}")
            return gdf
    
    def save_boundaries(self, 
                       gdf: gpd.GeoDataFrame,
                       output_path: str,
                       format: str = "geojson") -> bool:
        """
        Save boundary data to file.
        
        Args:
            gdf: GeoDataFrame to save
            output_path: Output file path
            format: Output format (geojson, shapefile, kml)
            
        Returns:
            Success status
        """
        try:
            if format.lower() == "geojson":
                gdf.to_file(output_path, driver="GeoJSON")
            elif format.lower() == "shapefile":
                gdf.to_file(output_path, driver="ESRI Shapefile")
            elif format.lower() == "kml":
                gdf.to_file(output_path, driver="KML")
            else:
                logger.error(f"Unsupported format: {format}")
                return False
            
            logger.info(f"Saved boundary data to: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving boundaries: {e}")
            return False

