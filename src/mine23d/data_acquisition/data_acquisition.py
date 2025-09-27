"""
Main Data Acquisition Module

Orchestrates data acquisition and preprocessing workflows.
"""

import logging
from pathlib import Path
from typing import List, Dict, Optional, Any

from .satellite_data import SatelliteDataProcessor
from .dem_processor import DEMProcessor
from .boundary_processor import BoundaryProcessor
from .data_catalog import DataCatalog

logger = logging.getLogger(__name__)


class DataAcquisition:
    """
    Main class for data acquisition and preprocessing.
    """
    
    def __init__(self, data_dir: str = "data"):
        """
        Initialize the data acquisition system.
        
        Args:
            data_dir: Base directory for data storage
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize processors
        self.satellite_processor = SatelliteDataProcessor(
            str(self.data_dir / "satellite")
        )
        self.dem_processor = DEMProcessor(
            str(self.data_dir / "dem")
        )
        self.boundary_processor = BoundaryProcessor(
            str(self.data_dir / "boundaries")
        )
        self.catalog = DataCatalog(
            str(self.data_dir / "catalog.db")
        )
        
        logger.info("Data acquisition system initialized")
    
    def add_satellite_data(self, 
                          file_path: str,
                          data_type: str,
                          sensor: str = None,
                          acquisition_date: str = None,
                          resolution: float = None,
                          crs: str = "EPSG:4326",
                          bounds: List[float] = None) -> str:
        """
        Add satellite data to the system.
        
        Args:
            file_path: Path to satellite data file
            data_type: Type of data (EO, SAR, etc.)
            sensor: Sensor name
            acquisition_date: Date of acquisition
            resolution: Spatial resolution in meters
            crs: Coordinate reference system
            bounds: Bounding box [minx, miny, maxx, maxy]
            
        Returns:
            Dataset ID
        """
        try:
            # Add to satellite processor
            dataset_id = self.satellite_processor.add_satellite_data(
                file_path, data_type, acquisition_date, sensor, resolution, crs, bounds
            )
            
            # Add to catalog
            self.catalog.add_satellite_data(
                file_path, data_type, sensor, acquisition_date, resolution, crs, bounds
            )
            
            logger.info(f"Added satellite data: {dataset_id}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"Error adding satellite data: {e}")
            return None
    
    def add_dem_data(self, 
                    file_path: str,
                    dem_type: str,
                    acquisition_date: str = None,
                    resolution: float = None,
                    vertical_accuracy: float = None,
                    crs: str = "EPSG:4326",
                    bounds: List[float] = None) -> str:
        """
        Add DEM data to the system.
        
        Args:
            file_path: Path to DEM file
            dem_type: Type of DEM (SRTM, ASTER, LiDAR, etc.)
            acquisition_date: Date of acquisition
            resolution: Spatial resolution in meters
            vertical_accuracy: Vertical accuracy in meters
            crs: Coordinate reference system
            bounds: Bounding box [minx, miny, maxx, maxy]
            
        Returns:
            Dataset ID
        """
        try:
            # Add to DEM processor
            dataset_id = self.dem_processor.add_dem_data(
                file_path, dem_type, acquisition_date, resolution, 
                vertical_accuracy, crs, bounds
            )
            
            # Add to catalog
            self.catalog.add_dem_data(
                file_path, dem_type, acquisition_date, resolution, 
                vertical_accuracy, crs, bounds
            )
            
            logger.info(f"Added DEM data: {dataset_id}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"Error adding DEM data: {e}")
            return None
    
    def add_boundary_data(self, 
                         file_path: str,
                         boundary_type: str,
                         level: str = None,
                         crs: str = "EPSG:4326",
                         bounds: List[float] = None) -> str:
        """
        Add boundary data to the system.
        
        Args:
            file_path: Path to boundary file
            boundary_type: Type of boundary (district, block, state, etc.)
            level: Administrative level
            crs: Coordinate reference system
            bounds: Bounding box [minx, miny, maxx, maxy]
            
        Returns:
            Dataset ID
        """
        try:
            # Add to catalog
            dataset_id = self.catalog.add_boundary_data(
                file_path, boundary_type, level, crs, bounds
            )
            
            logger.info(f"Added boundary data: {dataset_id}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"Error adding boundary data: {e}")
            return None
    
    def search_data(self, 
                   data_type: str = None,
                   bounds: List[float] = None,
                   date_range: tuple = None) -> List[Dict]:
        """
        Search for data in the system.
        
        Args:
            data_type: Type of data to search for
            bounds: Bounding box [minx, miny, maxx, maxy]
            date_range: Date range (start_date, end_date)
            
        Returns:
            List of matching datasets
        """
        try:
            return self.catalog.search_data(data_type, bounds, date_range)
            
        except Exception as e:
            logger.error(f"Error searching data: {e}")
            return []
    
    def get_data_summary(self) -> Dict[str, int]:
        """
        Get summary of data in the system.
        
        Returns:
            Dictionary with counts by data type
        """
        try:
            return self.catalog.get_data_summary()
            
        except Exception as e:
            logger.error(f"Error getting data summary: {e}")
            return {}
    
    def preprocess_satellite_data(self, 
                                 input_path: str,
                                 output_path: str,
                                 target_crs: str = "EPSG:4326",
                                 target_resolution: float = None,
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
            return self.satellite_processor.preprocess_image(
                input_path, output_path, target_crs, target_resolution, 
                apply_atmospheric_correction
            )
            
        except Exception as e:
            logger.error(f"Error preprocessing satellite data: {e}")
            return False
    
    def preprocess_dem_data(self, 
                           input_path: str,
                           output_path: str,
                           target_crs: str = "EPSG:4326",
                           target_resolution: float = None,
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
            return self.dem_processor.preprocess_dem(
                input_path, output_path, target_crs, target_resolution, 
                fill_nodata, smooth
            )
            
        except Exception as e:
            logger.error(f"Error preprocessing DEM data: {e}")
            return False

