"""
Volume Calculation Module

Implements Simpson's method and other algorithms for calculating
mining volumes from DEM data and detected mining areas.
"""

import logging
from typing import List, Dict, Optional, Tuple, Union
import numpy as np
import rasterio
from rasterio.mask import mask
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
from scipy import integrate
from scipy.interpolate import griddata
import math

logger = logging.getLogger(__name__)


class VolumeCalculator:
    """
    Calculates mining volumes using various methods including Simpson's rule.
    """
    
    def __init__(self):
        """Initialize the volume calculator."""
        self.methods = {
            'simpson': self._calculate_volume_simpson,
            'trapezoidal': self._calculate_volume_trapezoidal,
            'grid': self._calculate_volume_grid,
            'contour': self._calculate_volume_contour
        }
    
    def calculate_volume(self, 
                        dem_path: str,
                        mining_areas: gpd.GeoDataFrame,
                        method: str = 'simpson',
                        reference_elevation: Optional[float] = None,
                        output_path: Optional[str] = None) -> Dict:
        """
        Calculate mining volumes for detected areas.
        
        Args:
            dem_path: Path to DEM file
            mining_areas: GeoDataFrame with mining area polygons
            method: Volume calculation method
            reference_elevation: Reference elevation for volume calculation
            output_path: Path to save volume results
            
        Returns:
            Dictionary with volume calculations
        """
        try:
            if method not in self.methods:
                raise ValueError(f"Unknown method: {method}")
            
            results = {}
            
            with rasterio.open(dem_path) as src:
                for idx, row in mining_areas.iterrows():
                    # Extract DEM data for mining area
                    dem_data, transform = mask(src, [row.geometry], crop=True)
                    dem_data = dem_data[0]  # Get first band
                    
                    # Calculate volume for this area
                    volume_info = self.methods[method](
                        dem_data, transform, reference_elevation
                    )
                    
                    results[f"area_{idx}"] = {
                        'geometry': row.geometry,
                        'area_m2': row.geometry.area,
                        'volume_m3': volume_info['volume'],
                        'average_depth': volume_info['average_depth'],
                        'max_depth': volume_info['max_depth'],
                        'min_depth': volume_info['min_depth']
                    }
            
            # Calculate total volume
            total_volume = sum(result['volume_m3'] for result in results.values())
            total_area = sum(result['area_m2'] for result in results.values())
            
            results['summary'] = {
                'total_volume_m3': total_volume,
                'total_volume_hm3': total_volume / 1e6,  # Convert to hm³
                'total_area_m2': total_area,
                'total_area_ha': total_area / 10000,
                'average_depth': total_volume / total_area if total_area > 0 else 0
            }
            
            # Save results if output path provided
            if output_path:
                self._save_volume_results(results, output_path)
            
            logger.info(f"Volume calculation completed. Total volume: {total_volume:.2f} m³")
            return results
            
        except Exception as e:
            logger.error(f"Error calculating volumes: {e}")
            return {}
    
    def _calculate_volume_simpson(self, 
                                 dem_data: np.ndarray,
                                 transform: rasterio.transform.Affine,
                                 reference_elevation: Optional[float] = None) -> Dict:
        """
        Calculate volume using Simpson's rule.
        
        Args:
            dem_data: DEM data array
            transform: Raster transform
            reference_elevation: Reference elevation level
            
        Returns:
            Volume calculation results
        """
        # Remove no-data values
        valid_mask = ~np.isnan(dem_data) & (dem_data != -9999)
        if not np.any(valid_mask):
            return {'volume': 0, 'average_depth': 0, 'max_depth': 0, 'min_depth': 0}
        
        valid_data = dem_data[valid_mask]
        
        # Set reference elevation
        if reference_elevation is None:
            reference_elevation = np.percentile(valid_data, 95)  # Use 95th percentile as reference
        
        # Calculate depths
        depths = reference_elevation - valid_data
        depths = np.maximum(depths, 0)  # Only positive depths
        
        # Calculate pixel area
        pixel_area = abs(transform[0] * transform[4])  # |a * e|
        
        # Apply Simpson's rule for volume calculation
        # For 2D integration, we use composite Simpson's rule
        volume = self._simpson_2d_integration(depths, pixel_area)
        
        # Calculate statistics
        average_depth = np.mean(depths)
        max_depth = np.max(depths)
        min_depth = np.min(depths)
        
        return {
            'volume': volume,
            'average_depth': average_depth,
            'max_depth': max_depth,
            'min_depth': min_depth
        }
    
    def _simpson_2d_integration(self, depths: np.ndarray, pixel_area: float) -> float:
        """
        Apply Simpson's rule for 2D integration.
        
        Args:
            depths: Array of depth values
            pixel_area: Area of each pixel
            
        Returns:
            Calculated volume
        """
        # For simplicity, we'll use the composite Simpson's rule
        # In practice, you might want to implement a more sophisticated 2D version
        
        # Reshape to 2D if needed
        if depths.ndim == 1:
            # Assume square grid
            n = int(np.sqrt(len(depths)))
            if n * n != len(depths):
                # Fallback to simple sum
                return np.sum(depths) * pixel_area
            depths = depths.reshape(n, n)
        
        # Apply Simpson's rule in 2D
        h = 1  # Grid spacing (normalized)
        
        # Simpson's rule coefficients
        n_rows, n_cols = depths.shape
        
        # Create coefficient matrix
        coeffs = np.ones_like(depths)
        
        # Apply Simpson's rule coefficients
        for i in range(n_rows):
            for j in range(n_cols):
                if i == 0 or i == n_rows - 1:
                    coeffs[i, j] *= 1
                elif i % 2 == 1:
                    coeffs[i, j] *= 4
                else:
                    coeffs[i, j] *= 2
                
                if j == 0 or j == n_cols - 1:
                    coeffs[i, j] *= 1
                elif j % 2 == 1:
                    coeffs[i, j] *= 4
                else:
                    coeffs[i, j] *= 2
        
        # Calculate volume
        volume = (h * h / 9) * np.sum(coeffs * depths) * pixel_area
        
        return volume
    
    def _calculate_volume_trapezoidal(self, 
                                    dem_data: np.ndarray,
                                    transform: rasterio.transform.Affine,
                                    reference_elevation: Optional[float] = None) -> Dict:
        """
        Calculate volume using trapezoidal rule.
        
        Args:
            dem_data: DEM data array
            transform: Raster transform
            reference_elevation: Reference elevation level
            
        Returns:
            Volume calculation results
        """
        # Remove no-data values
        valid_mask = ~np.isnan(dem_data) & (dem_data != -9999)
        if not np.any(valid_mask):
            return {'volume': 0, 'average_depth': 0, 'max_depth': 0, 'min_depth': 0}
        
        valid_data = dem_data[valid_mask]
        
        # Set reference elevation
        if reference_elevation is None:
            reference_elevation = np.percentile(valid_data, 95)
        
        # Calculate depths
        depths = reference_elevation - valid_data
        depths = np.maximum(depths, 0)
        
        # Calculate pixel area
        pixel_area = abs(transform[0] * transform[4])
        
        # Apply trapezoidal rule
        volume = np.sum(depths) * pixel_area
        
        # Calculate statistics
        average_depth = np.mean(depths)
        max_depth = np.max(depths)
        min_depth = np.min(depths)
        
        return {
            'volume': volume,
            'average_depth': average_depth,
            'max_depth': max_depth,
            'min_depth': min_depth
        }
    
    def _calculate_volume_grid(self, 
                              dem_data: np.ndarray,
                              transform: rasterio.transform.Affine,
                              reference_elevation: Optional[float] = None) -> Dict:
        """
        Calculate volume using grid-based method.
        
        Args:
            dem_data: DEM data array
            transform: Raster transform
            reference_elevation: Reference elevation level
            
        Returns:
            Volume calculation results
        """
        # Remove no-data values
        valid_mask = ~np.isnan(dem_data) & (dem_data != -9999)
        if not np.any(valid_mask):
            return {'volume': 0, 'average_depth': 0, 'max_depth': 0, 'min_depth': 0}
        
        valid_data = dem_data[valid_mask]
        
        # Set reference elevation
        if reference_elevation is None:
            reference_elevation = np.percentile(valid_data, 95)
        
        # Calculate depths
        depths = reference_elevation - valid_data
        depths = np.maximum(depths, 0)
        
        # Calculate pixel area
        pixel_area = abs(transform[0] * transform[4])
        
        # Grid-based volume calculation
        # This method treats each pixel as a rectangular prism
        volume = np.sum(depths) * pixel_area
        
        # Calculate statistics
        average_depth = np.mean(depths)
        max_depth = np.max(depths)
        min_depth = np.min(depths)
        
        return {
            'volume': volume,
            'average_depth': average_depth,
            'max_depth': max_depth,
            'min_depth': min_depth
        }
    
    def _calculate_volume_contour(self, 
                                 dem_data: np.ndarray,
                                 transform: rasterio.transform.Affine,
                                 reference_elevation: Optional[float] = None) -> Dict:
        """
        Calculate volume using contour-based method.
        
        Args:
            dem_data: DEM data array
            transform: Raster transform
            reference_elevation: Reference elevation level
            
        Returns:
            Volume calculation results
        """
        # Remove no-data values
        valid_mask = ~np.isnan(dem_data) & (dem_data != -9999)
        if not np.any(valid_mask):
            return {'volume': 0, 'average_depth': 0, 'max_depth': 0, 'min_depth': 0}
        
        valid_data = dem_data[valid_mask]
        
        # Set reference elevation
        if reference_elevation is None:
            reference_elevation = np.percentile(valid_data, 95)
        
        # Calculate depths
        depths = reference_elevation - valid_data
        depths = np.maximum(depths, 0)
        
        # Calculate pixel area
        pixel_area = abs(transform[0] * transform[4])
        
        # Contour-based volume calculation
        # This is a simplified version - in practice, you'd use actual contour lines
        volume = np.sum(depths) * pixel_area
        
        # Calculate statistics
        average_depth = np.mean(depths)
        max_depth = np.max(depths)
        min_depth = np.min(depths)
        
        return {
            'volume': volume,
            'average_depth': average_depth,
            'max_depth': max_depth,
            'min_depth': min_depth
        }
    
    def _save_volume_results(self, results: Dict, output_path: str):
        """
        Save volume calculation results to file.
        
        Args:
            results: Volume calculation results
            output_path: Path to save results
        """
        try:
            # Create GeoDataFrame with results
            geometries = []
            volumes = []
            areas = []
            avg_depths = []
            max_depths = []
            min_depths = []
            
            for key, result in results.items():
                if key != 'summary':
                    geometries.append(result['geometry'])
                    volumes.append(result['volume_m3'])
                    areas.append(result['area_m2'])
                    avg_depths.append(result['average_depth'])
                    max_depths.append(result['max_depth'])
                    min_depths.append(result['min_depth'])
            
            gdf = gpd.GeoDataFrame({
                'volume_m3': volumes,
                'area_m2': areas,
                'avg_depth_m': avg_depths,
                'max_depth_m': max_depths,
                'min_depth_m': min_depths,
                'geometry': geometries
            })
            
            # Save to file
            gdf.to_file(output_path, driver='GeoJSON')
            
            # Save summary as JSON
            summary_path = output_path.replace('.geojson', '_summary.json')
            import json
            with open(summary_path, 'w') as f:
                json.dump(results['summary'], f, indent=2)
            
            logger.info(f"Volume results saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving volume results: {e}")
    
    def calculate_volume_change(self, 
                               dem1_path: str,
                               dem2_path: str,
                               mining_areas: gpd.GeoDataFrame,
                               output_path: Optional[str] = None) -> Dict:
        """
        Calculate volume change between two time periods.
        
        Args:
            dem1_path: Path to first DEM
            dem2_path: Path to second DEM
            mining_areas: GeoDataFrame with mining area polygons
            output_path: Path to save results
            
        Returns:
            Volume change calculations
        """
        try:
            # Calculate volumes for both time periods
            volumes1 = self.calculate_volume(dem1_path, mining_areas)
            volumes2 = self.calculate_volume(dem2_path, mining_areas)
            
            # Calculate changes
            changes = {}
            for key in volumes1:
                if key != 'summary':
                    change = volumes2[key]['volume_m3'] - volumes1[key]['volume_m3']
                    changes[key] = {
                        'volume_change_m3': change,
                        'volume_change_percent': (change / volumes1[key]['volume_m3'] * 100) 
                                                if volumes1[key]['volume_m3'] > 0 else 0,
                        'initial_volume': volumes1[key]['volume_m3'],
                        'final_volume': volumes2[key]['volume_m3']
                    }
            
            # Calculate total change
            total_change = volumes2['summary']['total_volume_m3'] - volumes1['summary']['total_volume_m3']
            changes['summary'] = {
                'total_volume_change_m3': total_change,
                'total_volume_change_percent': (total_change / volumes1['summary']['total_volume_m3'] * 100)
                                              if volumes1['summary']['total_volume_m3'] > 0 else 0,
                'initial_total_volume': volumes1['summary']['total_volume_m3'],
                'final_total_volume': volumes2['summary']['total_volume_m3']
            }
            
            # Save results if output path provided
            if output_path:
                self._save_volume_results(changes, output_path)
            
            logger.info(f"Volume change calculation completed. Total change: {total_change:.2f} m³")
            return changes
            
        except Exception as e:
            logger.error(f"Error calculating volume change: {e}")
            return {}

