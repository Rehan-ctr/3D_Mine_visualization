"""
DEM (Digital Elevation Model) Processing Module

Handles DEM data acquisition, preprocessing, and analysis for mining depth estimation.
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.crs import CRS
import geopandas as gpd
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class DEMProcessor:
    """
    Processes Digital Elevation Model (DEM) data for mining analysis.
    """
    
    def __init__(self, data_dir: str = "data/dem"):
        """
        Initialize the DEM processor.
        
        Args:
            data_dir: Directory to store DEM data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.catalog_file = self.data_dir / "dem_catalog.json"
        self.catalog = self._load_catalog()
        
    def _load_catalog(self) -> Dict:
        """Load or create DEM catalog."""
        if self.catalog_file.exists():
            with open(self.catalog_file, 'r') as f:
                return json.load(f)
        return {"dem_datasets": [], "metadata": {"created": datetime.now().isoformat()}}
    
    def _save_catalog(self):
        """Save catalog to file."""
        with open(self.catalog_file, 'w') as f:
            json.dump(self.catalog, f, indent=2)
    
    def add_dem_data(self, 
                     file_path: str,
                     dem_type: str,
                      acquisition_date: str,
                      resolution: float,
                      vertical_accuracy: float,
                      crs: str = "EPSG:4326",
                      bounds: Optional[Tuple[float, float, float, float]] = None) -> str:
        """
        Add DEM data to the catalog.
        
        Args:
            file_path: Path to DEM file
            dem_type: Type of DEM (SRTM, ASTER, LiDAR, etc.)
            acquisition_date: Date of acquisition
            resolution: Spatial resolution in meters
            vertical_accuracy: Vertical accuracy in meters
            crs: Coordinate reference system
            bounds: Bounding box (minx, miny, maxx, maxy)
            
        Returns:
            DEM dataset ID
        """
        dataset_id = f"DEM_{dem_type}_{acquisition_date.replace('-', '')}"
        
        # Get bounds if not provided
        if bounds is None:
            with rasterio.open(file_path) as src:
                bounds = src.bounds
        
        dataset_info = {
            "id": dataset_id,
            "file_path": str(file_path),
            "dem_type": dem_type,
            "acquisition_date": acquisition_date,
            "resolution": resolution,
            "vertical_accuracy": vertical_accuracy,
            "crs": crs,
            "bounds": bounds,
            "added_date": datetime.now().isoformat()
        }
        
        self.catalog["dem_datasets"].append(dataset_info)
        self._save_catalog()
        
        logger.info(f"Added DEM data: {dataset_id}")
        return dataset_id
    
    def preprocess_dem(self, 
                      input_path: str, 
                      output_path: str,
                      target_crs: str = "EPSG:4326",
                      target_resolution: Optional[float] = None,
                      fill_nodata: bool = True,
                      smooth: bool = False) -> bool:
        """
        Preprocess DEM data.
        
        Args:
            input_path: Path to input DEM
            output_path: Path to save processed DEM
            target_crs: Target coordinate reference system
            target_resolution: Target resolution in meters
            fill_nodata: Whether to fill no-data values
            smooth: Whether to apply smoothing
            
        Returns:
            Success status
        """
        try:
            with rasterio.open(input_path) as src:
                # Calculate transform if reprojecting
                if src.crs != CRS.from_string(target_crs):
                    transform, width, height = calculate_default_transform(
                        src.crs, target_crs, src.width, src.height, *src.bounds
                    )
                else:
                    transform = src.transform
                    width = src.width
                    height = src.height
                
                # Create output profile
                profile = src.profile.copy()
                profile.update({
                    'crs': target_crs,
                    'transform': transform,
                    'width': width,
                    'height': height
                })
                
                # Process and save
                with rasterio.open(output_path, 'w', **profile) as dst:
                    for i in range(1, src.count + 1):
                        # Read band
                        band = src.read(i)
                        
                        # Fill no-data values
                        if fill_nodata and src.nodata is not None:
                            band = self._fill_nodata(band, src.nodata)
                        
                        # Apply smoothing
                        if smooth:
                            band = self._smooth_dem(band)
                        
                        # Reproject if necessary
                        if src.crs != CRS.from_string(target_crs):
                            reproject(
                                source=band,
                                destination=rasterio.band(dst, i),
                                src_transform=src.transform,
                                src_crs=src.crs,
                                dst_transform=transform,
                                dst_crs=target_crs,
                                resampling=Resampling.bilinear
                            )
                        else:
                            dst.write(band, i)
                
                logger.info(f"Preprocessed DEM saved to: {output_path}")
                return True
                
        except Exception as e:
            logger.error(f"Error preprocessing DEM: {e}")
            return False
    
    def _fill_nodata(self, band: np.ndarray, nodata_value: float) -> np.ndarray:
        """
        Fill no-data values using interpolation.
        
        Args:
            band: Input DEM band
            nodata_value: No-data value
            
        Returns:
            DEM with filled no-data values
        """
        from scipy import ndimage
        
        # Create mask for no-data values
        mask = (band == nodata_value) | np.isnan(band)
        
        if not np.any(mask):
            return band
        
        # Fill using distance-weighted interpolation
        filled = band.copy()
        filled[mask] = 0
        
        # Use distance transform for interpolation
        distance = ndimage.distance_transform_edt(mask)
        filled = ndimage.gaussian_filter(filled, sigma=1)
        
        # Restore original values where not masked
        filled[~mask] = band[~mask]
        
        return filled
    
    def _smooth_dem(self, band: np.ndarray) -> np.ndarray:
        """
        Apply smoothing to DEM to reduce noise.
        
        Args:
            band: Input DEM band
            
        Returns:
            Smoothed DEM
        """
        from scipy import ndimage
        
        # Apply Gaussian filter for smoothing
        smoothed = ndimage.gaussian_filter(band, sigma=0.5)
        
        return smoothed
    
    def calculate_slope(self, dem_path: str, output_path: str) -> bool:
        """
        Calculate slope from DEM.
        
        Args:
            dem_path: Path to DEM file
            output_path: Path to save slope raster
            
        Returns:
            Success status
        """
        try:
            with rasterio.open(dem_path) as src:
                # Read elevation data
                elevation = src.read(1)
                
                # Calculate slope using numpy gradient
                dy, dx = np.gradient(elevation)
                
                # Calculate slope in degrees
                slope = np.arctan(np.sqrt(dx**2 + dy**2)) * 180 / np.pi
                
                # Create output profile
                profile = src.profile.copy()
                profile.update({'dtype': 'float32', 'nodata': -9999})
                
                # Save slope raster
                with rasterio.open(output_path, 'w', **profile) as dst:
                    dst.write(slope, 1)
                
                logger.info(f"Slope calculated and saved to: {output_path}")
                return True
                
        except Exception as e:
            logger.error(f"Error calculating slope: {e}")
            return False
    
    def calculate_aspect(self, dem_path: str, output_path: str) -> bool:
        """
        Calculate aspect from DEM.
        
        Args:
            dem_path: Path to DEM file
            output_path: Path to save aspect raster
            
        Returns:
            Success status
        """
        try:
            with rasterio.open(dem_path) as src:
                # Read elevation data
                elevation = src.read(1)
                
                # Calculate aspect using numpy gradient
                dy, dx = np.gradient(elevation)
                
                # Calculate aspect in degrees
                aspect = np.arctan2(dy, -dx) * 180 / np.pi
                aspect = (aspect + 360) % 360  # Convert to 0-360 range
                
                # Create output profile
                profile = src.profile.copy()
                profile.update({'dtype': 'float32', 'nodata': -9999})
                
                # Save aspect raster
                with rasterio.open(output_path, 'w', **profile) as dst:
                    dst.write(aspect, 1)
                
                logger.info(f"Aspect calculated and saved to: {output_path}")
                return True
                
        except Exception as e:
            logger.error(f"Error calculating aspect: {e}")
            return False
    
    def create_difference_dem(self, 
                             dem1_path: str, 
                             dem2_path: str, 
                             output_path: str) -> bool:
        """
        Create difference DEM for change detection.
        
        Args:
            dem1_path: Path to first DEM
            dem2_path: Path to second DEM
            output_path: Path to save difference DEM
            
        Returns:
            Success status
        """
        try:
            with rasterio.open(dem1_path) as src1, rasterio.open(dem2_path) as src2:
                # Ensure same dimensions
                if src1.shape != src2.shape:
                    logger.error("DEMs must have the same dimensions")
                    return False
                
                # Read elevation data
                elevation1 = src1.read(1)
                elevation2 = src2.read(1)
                
                # Calculate difference
                difference = elevation2 - elevation1
                
                # Create output profile
                profile = src1.profile.copy()
                profile.update({'dtype': 'float32'})
                
                # Save difference DEM
                with rasterio.open(output_path, 'w', **profile) as dst:
                    dst.write(difference, 1)
                
                logger.info(f"Difference DEM created and saved to: {output_path}")
                return True
                
        except Exception as e:
            logger.error(f"Error creating difference DEM: {e}")
            return False
    
    def extract_elevation_profile(self, 
                                 dem_path: str, 
                                 start_point: Tuple[float, float],
                                 end_point: Tuple[float, float],
                                 num_points: int = 100) -> Tuple[np.ndarray, np.ndarray]:
        """
        Extract elevation profile along a line.
        
        Args:
            dem_path: Path to DEM file
            start_point: Start point (x, y)
            end_point: End point (x, y)
            num_points: Number of points along profile
            
        Returns:
            Tuple of (distances, elevations)
        """
        try:
            with rasterio.open(dem_path) as src:
                # Create line of points
                x_coords = np.linspace(start_point[0], end_point[0], num_points)
                y_coords = np.linspace(start_point[1], end_point[1], num_points)
                
                # Sample elevation values
                elevations = []
                for x, y in zip(x_coords, y_coords):
                    row, col = src.index(x, y)
                    elevation = src.read(1)[row, col]
                    elevations.append(elevation)
                
                # Calculate distances
                distances = np.sqrt((x_coords - start_point[0])**2 + 
                                   (y_coords - start_point[1])**2)
                
                return distances, np.array(elevations)
                
        except Exception as e:
            logger.error(f"Error extracting elevation profile: {e}")
            return np.array([]), np.array([])

