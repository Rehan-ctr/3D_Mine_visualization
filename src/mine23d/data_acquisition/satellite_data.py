"""
Satellite Data Processing Module

Handles acquisition, preprocessing, and cataloging of satellite imagery
including EO (Earth Observation) and SAR (Synthetic Aperture Radar) data.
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


class SatelliteDataProcessor:
    """
    Processes satellite imagery data including atmospheric correction,
    georeferencing, and data cataloging.
    """
    
    def __init__(self, data_dir: str = "data/satellite"):
        """
        Initialize the satellite data processor.
        
        Args:
            data_dir: Directory to store satellite data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.catalog_file = self.data_dir / "catalog.json"
        self.catalog = self._load_catalog()
        
    def _load_catalog(self) -> Dict:
        """Load or create data catalog."""
        if self.catalog_file.exists():
            with open(self.catalog_file, 'r') as f:
                return json.load(f)
        return {"datasets": [], "metadata": {"created": datetime.now().isoformat()}}
    
    def _save_catalog(self):
        """Save catalog to file."""
        with open(self.catalog_file, 'w') as f:
            json.dump(self.catalog, f, indent=2)
    
    def add_satellite_data(self, 
                          file_path: str, 
                          data_type: str,
                          acquisition_date: str,
                          sensor: str,
                          resolution: float,
                          crs: str = "EPSG:4326",
                          bounds: Optional[Tuple[float, float, float, float]] = None) -> str:
        """
        Add satellite data to the catalog.
        
        Args:
            file_path: Path to satellite data file
            data_type: Type of data (EO, SAR, etc.)
            acquisition_date: Date of acquisition
            sensor: Sensor name
            resolution: Spatial resolution in meters
            crs: Coordinate reference system
            bounds: Bounding box (minx, miny, maxx, maxy)
            
        Returns:
            Dataset ID
        """
        dataset_id = f"{data_type}_{sensor}_{acquisition_date.replace('-', '')}"
        
        # Get bounds if not provided
        if bounds is None:
            with rasterio.open(file_path) as src:
                bounds = src.bounds
        
        dataset_info = {
            "id": dataset_id,
            "file_path": str(file_path),
            "data_type": data_type,
            "sensor": sensor,
            "acquisition_date": acquisition_date,
            "resolution": resolution,
            "crs": crs,
            "bounds": bounds,
            "added_date": datetime.now().isoformat()
        }
        
        self.catalog["datasets"].append(dataset_info)
        self._save_catalog()
        
        logger.info(f"Added satellite data: {dataset_id}")
        return dataset_id
    
    def preprocess_image(self, 
                        input_path: str, 
                        output_path: str,
                        target_crs: str = "EPSG:4326",
                        target_resolution: Optional[float] = None,
                        apply_atmospheric_correction: bool = True) -> bool:
        """
        Preprocess satellite imagery.
        
        Args:
            input_path: Path to input image
            output_path: Path to save processed image
            target_crs: Target coordinate reference system
            target_resolution: Target resolution in meters
            apply_atmospheric_correction: Whether to apply atmospheric correction
            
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
                
                # Determine target resolution
                if target_resolution is None:
                    target_resolution = src.res[0]
                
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
                        
                        # Apply atmospheric correction if requested
                        if apply_atmospheric_correction:
                            band = self._apply_atmospheric_correction(band)
                        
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
                
                logger.info(f"Preprocessed image saved to: {output_path}")
                return True
                
        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            return False
    
    def _apply_atmospheric_correction(self, band: np.ndarray) -> np.ndarray:
        """
        Apply basic atmospheric correction.
        
        Args:
            band: Input image band
            
        Returns:
            Corrected band
        """
        # Simple dark object subtraction
        min_val = np.percentile(band, 1)
        corrected = np.maximum(band - min_val, 0)
        
        # Normalize to 0-1 range
        max_val = np.percentile(corrected, 99)
        corrected = np.clip(corrected / max_val, 0, 1)
        
        return corrected
    
    def get_data_by_bounds(self, 
                          bounds: Tuple[float, float, float, float],
                          data_type: Optional[str] = None) -> List[Dict]:
        """
        Get satellite data within specified bounds.
        
        Args:
            bounds: Bounding box (minx, miny, maxx, maxy)
            data_type: Filter by data type
            
        Returns:
            List of matching datasets
        """
        minx, miny, maxx, maxy = bounds
        matching_datasets = []
        
        for dataset in self.catalog["datasets"]:
            if data_type and dataset["data_type"] != data_type:
                continue
                
            ds_bounds = dataset["bounds"]
            # Check for overlap
            if (ds_bounds[0] < maxx and ds_bounds[2] > minx and 
                ds_bounds[1] < maxy and ds_bounds[3] > miny):
                matching_datasets.append(dataset)
        
        return matching_datasets
    
    def create_image_stack(self, 
                          datasets: List[str],
                          output_path: str,
                          target_crs: str = "EPSG:4326") -> bool:
        """
        Create a multi-temporal image stack.
        
        Args:
            datasets: List of dataset IDs
            output_path: Path to save stacked image
            target_crs: Target coordinate reference system
            
        Returns:
            Success status
        """
        try:
            # Get dataset information
            dataset_info = []
            for dataset_id in datasets:
                for ds in self.catalog["datasets"]:
                    if ds["id"] == dataset_id:
                        dataset_info.append(ds)
                        break
            
            if not dataset_info:
                logger.error("No valid datasets found")
                return False
            
            # Read first image to get dimensions
            with rasterio.open(dataset_info[0]["file_path"]) as src:
                profile = src.profile.copy()
                profile.update({'count': len(datasets)})
            
            # Create stacked image
            with rasterio.open(output_path, 'w', **profile) as dst:
                for i, ds_info in enumerate(dataset_info, 1):
                    with rasterio.open(ds_info["file_path"]) as src:
                        # Read and reproject if necessary
                        if src.crs != CRS.from_string(target_crs):
                            data = np.zeros((src.height, src.width), dtype=src.dtypes[0])
                            reproject(
                                source=rasterio.band(src, 1),
                                destination=data,
                                src_transform=src.transform,
                                src_crs=src.crs,
                                dst_transform=dst.transform,
                                dst_crs=target_crs,
                                resampling=Resampling.bilinear
                            )
                        else:
                            data = src.read(1)
                        
                        dst.write(data, i)
            
            logger.info(f"Image stack created: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating image stack: {e}")
            return False

