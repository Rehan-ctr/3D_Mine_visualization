"""
Spatial Analysis Module

Provides spatial analysis capabilities for mining detection
and area analysis.
"""

import logging
from typing import List, Dict, Optional, Tuple
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
from scipy import ndimage
from sklearn.cluster import DBSCAN

logger = logging.getLogger(__name__)


class SpatialAnalyzer:
    """
    Performs spatial analysis on mining areas and satellite data.
    """
    
    def __init__(self):
        """Initialize the spatial analyzer."""
        pass
    
    def analyze_spatial_patterns(self, 
                                mining_areas: gpd.GeoDataFrame,
                                satellite_image: np.ndarray = None) -> Dict:
        """
        Analyze spatial patterns in mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            satellite_image: Optional satellite image array
            
        Returns:
            Dictionary with spatial analysis results
        """
        try:
            results = {}
            
            # Basic statistics
            results['total_areas'] = len(mining_areas)
            results['total_area_m2'] = mining_areas.geometry.area.sum()
            results['total_area_ha'] = results['total_area_m2'] / 10000
            
            # Area statistics
            areas = mining_areas.geometry.area
            results['mean_area_m2'] = areas.mean()
            results['median_area_m2'] = areas.median()
            results['std_area_m2'] = areas.std()
            results['min_area_m2'] = areas.min()
            results['max_area_m2'] = areas.max()
            
            # Spatial distribution
            if len(mining_areas) > 1:
                centroids = mining_areas.geometry.centroid
                results['centroid_x'] = centroids.x.mean()
                results['centroid_y'] = centroids.y.mean()
                
                # Calculate spread
                results['spread_x'] = centroids.x.std()
                results['spread_y'] = centroids.y.std()
            
            # Clustering analysis
            if len(mining_areas) > 2:
                cluster_results = self._analyze_clustering(mining_areas)
                results.update(cluster_results)
            
            logger.info(f"Spatial analysis completed for {len(mining_areas)} areas")
            return results
            
        except Exception as e:
            logger.error(f"Error in spatial analysis: {e}")
            return {}
    
    def _analyze_clustering(self, mining_areas: gpd.GeoDataFrame) -> Dict:
        """
        Analyze clustering patterns in mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            
        Returns:
            Clustering analysis results
        """
        try:
            # Get centroids
            centroids = mining_areas.geometry.centroid
            coords = np.array([[c.x, c.y] for c in centroids])
            
            # Perform DBSCAN clustering
            clustering = DBSCAN(eps=0.1, min_samples=2).fit(coords)
            
            # Count clusters
            n_clusters = len(set(clustering.labels_)) - (1 if -1 in clustering.labels_ else 0)
            n_noise = list(clustering.labels_).count(-1)
            
            return {
                'n_clusters': n_clusters,
                'n_noise_points': n_noise,
                'cluster_labels': clustering.labels_.tolist()
            }
            
        except Exception as e:
            logger.error(f"Error in clustering analysis: {e}")
            return {}
    
    def calculate_proximity_metrics(self, 
                                   mining_areas: gpd.GeoDataFrame,
                                   reference_areas: gpd.GeoDataFrame = None) -> Dict:
        """
        Calculate proximity metrics for mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            reference_areas: Optional reference areas (e.g., settlements)
            
        Returns:
            Proximity metrics
        """
        try:
            results = {}
            
            if len(mining_areas) < 2:
                return results
            
            # Calculate distances between mining areas
            distances = []
            for i, area1 in mining_areas.iterrows():
                for j, area2 in mining_areas.iterrows():
                    if i < j:  # Avoid duplicates and self-comparison
                        dist = area1.geometry.distance(area2.geometry)
                        distances.append(dist)
            
            if distances:
                distances = np.array(distances)
                results['mean_distance'] = distances.mean()
                results['min_distance'] = distances.min()
                results['max_distance'] = distances.max()
                results['std_distance'] = distances.std()
            
            # Calculate proximity to reference areas if provided
            if reference_areas is not None and len(reference_areas) > 0:
                ref_distances = []
                for _, mining_area in mining_areas.iterrows():
                    min_dist = min(
                        mining_area.geometry.distance(ref_area.geometry)
                        for _, ref_area in reference_areas.iterrows()
                    )
                    ref_distances.append(min_dist)
                
                if ref_distances:
                    ref_distances = np.array(ref_distances)
                    results['mean_ref_distance'] = ref_distances.mean()
                    results['min_ref_distance'] = ref_distances.min()
                    results['max_ref_distance'] = ref_distances.max()
            
            return results
            
        except Exception as e:
            logger.error(f"Error calculating proximity metrics: {e}")
            return {}
    
    def detect_illegal_mining(self, 
                             mining_areas: gpd.GeoDataFrame,
                             authorized_areas: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """
        Detect illegal mining areas outside authorized zones.
        
        Args:
            mining_areas: GeoDataFrame with detected mining areas
            authorized_areas: GeoDataFrame with authorized mining areas
            
        Returns:
            GeoDataFrame with illegal mining areas
        """
        try:
            # Find mining areas that don't intersect with authorized areas
            illegal_areas = []
            
            for idx, mining_area in mining_areas.iterrows():
                intersects = False
                for _, auth_area in authorized_areas.iterrows():
                    if mining_area.geometry.intersects(auth_area.geometry):
                        intersects = True
                        break
                
                if not intersects:
                    illegal_areas.append(mining_area)
            
            if illegal_areas:
                illegal_gdf = gpd.GeoDataFrame(illegal_areas)
                illegal_gdf['illegal_type'] = 'outside_authorized_area'
                logger.info(f"Found {len(illegal_gdf)} illegal mining areas")
                return illegal_gdf
            else:
                logger.info("No illegal mining areas detected")
                return gpd.GeoDataFrame()
                
        except Exception as e:
            logger.error(f"Error detecting illegal mining: {e}")
            return gpd.GeoDataFrame()
    
    def calculate_fragmentation_index(self, mining_areas: gpd.GeoDataFrame) -> float:
        """
        Calculate fragmentation index for mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            
        Returns:
            Fragmentation index (0-1, higher = more fragmented)
        """
        try:
            if len(mining_areas) == 0:
                return 0.0
            
            # Calculate total area
            total_area = mining_areas.geometry.area.sum()
            
            # Calculate number of patches
            n_patches = len(mining_areas)
            
            # Calculate mean patch size
            mean_patch_size = total_area / n_patches
            
            # Calculate coefficient of variation of patch sizes
            patch_sizes = mining_areas.geometry.area
            cv = patch_sizes.std() / patch_sizes.mean() if patch_sizes.mean() > 0 else 0
            
            # Simple fragmentation index
            fragmentation = min(cv, 1.0)
            
            return fragmentation
            
        except Exception as e:
            logger.error(f"Error calculating fragmentation index: {e}")
            return 0.0

