"""
Spatial Analysis Module for Mining Areas

Provides spatial analysis capabilities for mining area analysis
and statistical calculations.
"""

import logging
from typing import List, Dict, Optional, Tuple
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
from scipy import ndimage
from scipy.spatial import distance
from sklearn.cluster import DBSCAN

logger = logging.getLogger(__name__)


class SpatialAnalyzer:
    """
    Performs spatial analysis on mining areas and related data.
    """
    
    def __init__(self):
        """Initialize the spatial analyzer."""
        pass
    
    def analyze_mining_distribution(self, 
                                  mining_areas: gpd.GeoDataFrame) -> Dict:
        """
        Analyze spatial distribution of mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            
        Returns:
            Dictionary with distribution analysis results
        """
        try:
            results = {}
            
            if len(mining_areas) == 0:
                return results
            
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
            
            # Spatial extent
            bounds = mining_areas.total_bounds
            results['minx'] = bounds[0]
            results['miny'] = bounds[1]
            results['maxx'] = bounds[2]
            results['maxy'] = bounds[3]
            results['extent_x'] = bounds[2] - bounds[0]
            results['extent_y'] = bounds[3] - bounds[1]
            
            # Centroid analysis
            centroids = mining_areas.geometry.centroid
            results['centroid_x'] = centroids.x.mean()
            results['centroid_y'] = centroids.y.mean()
            results['centroid_std_x'] = centroids.x.std()
            results['centroid_std_y'] = centroids.y.std()
            
            # Density analysis
            if results['extent_x'] > 0 and results['extent_y'] > 0:
                results['density_areas_per_km2'] = results['total_areas'] / (results['extent_x'] * results['extent_y'] / 1e6)
                results['density_area_per_km2'] = results['total_area_ha'] / (results['extent_x'] * results['extent_y'] / 1e6)
            
            logger.info(f"Spatial distribution analysis completed for {len(mining_areas)} areas")
            return results
            
        except Exception as e:
            logger.error(f"Error analyzing mining distribution: {e}")
            return {}
    
    def analyze_clustering(self, 
                         mining_areas: gpd.GeoDataFrame,
                         eps: float = 0.1,
                         min_samples: int = 2) -> Dict:
        """
        Analyze clustering patterns in mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            eps: DBSCAN epsilon parameter
            min_samples: DBSCAN minimum samples parameter
            
        Returns:
            Dictionary with clustering analysis results
        """
        try:
            results = {}
            
            if len(mining_areas) < 2:
                results['n_clusters'] = 0
                results['n_noise'] = len(mining_areas)
                results['cluster_labels'] = []
                return results
            
            # Get centroids
            centroids = mining_areas.geometry.centroid
            coords = np.array([[c.x, c.y] for c in centroids])
            
            # Perform DBSCAN clustering
            clustering = DBSCAN(eps=eps, min_samples=min_samples).fit(coords)
            
            # Analyze results
            n_clusters = len(set(clustering.labels_)) - (1 if -1 in clustering.labels_ else 0)
            n_noise = list(clustering.labels_).count(-1)
            
            results['n_clusters'] = n_clusters
            results['n_noise'] = n_noise
            results['cluster_labels'] = clustering.labels_.tolist()
            results['clustering_ratio'] = (len(mining_areas) - n_noise) / len(mining_areas)
            
            # Analyze cluster sizes
            if n_clusters > 0:
                cluster_sizes = []
                for cluster_id in range(n_clusters):
                    cluster_mask = clustering.labels_ == cluster_id
                    cluster_size = cluster_mask.sum()
                    cluster_sizes.append(cluster_size)
                
                results['mean_cluster_size'] = np.mean(cluster_sizes)
                results['std_cluster_size'] = np.std(cluster_sizes)
                results['max_cluster_size'] = np.max(cluster_sizes)
                results['min_cluster_size'] = np.min(cluster_sizes)
            
            logger.info(f"Clustering analysis completed: {n_clusters} clusters, {n_noise} noise points")
            return results
            
        except Exception as e:
            logger.error(f"Error analyzing clustering: {e}")
            return {}
    
    def calculate_proximity_metrics(self, 
                                   mining_areas: gpd.GeoDataFrame,
                                   reference_points: gpd.GeoDataFrame = None) -> Dict:
        """
        Calculate proximity metrics for mining areas.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            reference_points: Optional reference points (e.g., settlements, roads)
            
        Returns:
            Dictionary with proximity metrics
        """
        try:
            results = {}
            
            if len(mining_areas) < 2:
                return results
            
            # Calculate distances between mining areas
            centroids = mining_areas.geometry.centroid
            coords = np.array([[c.x, c.y] for c in centroids])
            
            # Calculate pairwise distances
            distances = distance.pdist(coords)
            
            if len(distances) > 0:
                results['mean_distance'] = np.mean(distances)
                results['min_distance'] = np.min(distances)
                results['max_distance'] = np.max(distances)
                results['std_distance'] = np.std(distances)
                results['median_distance'] = np.median(distances)
            
            # Calculate proximity to reference points if provided
            if reference_points is not None and len(reference_points) > 0:
                ref_distances = []
                for _, mining_area in mining_areas.iterrows():
                    min_dist = min(
                        mining_area.geometry.distance(ref_point.geometry)
                        for _, ref_point in reference_points.iterrows()
                    )
                    ref_distances.append(min_dist)
                
                if ref_distances:
                    ref_distances = np.array(ref_distances)
                    results['mean_ref_distance'] = np.mean(ref_distances)
                    results['min_ref_distance'] = np.min(ref_distances)
                    results['max_ref_distance'] = np.max(ref_distances)
                    results['std_ref_distance'] = np.std(ref_distances)
            
            logger.info("Proximity metrics calculated successfully")
            return results
            
        except Exception as e:
            logger.error(f"Error calculating proximity metrics: {e}")
            return {}
    
    def calculate_fragmentation_index(self, 
                                    mining_areas: gpd.GeoDataFrame) -> float:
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
            if patch_sizes.mean() > 0:
                cv = patch_sizes.std() / patch_sizes.mean()
            else:
                cv = 0
            
            # Calculate fragmentation index
            # Higher CV indicates more fragmentation
            fragmentation = min(cv, 1.0)
            
            logger.info(f"Fragmentation index calculated: {fragmentation:.3f}")
            return fragmentation
            
        except Exception as e:
            logger.error(f"Error calculating fragmentation index: {e}")
            return 0.0
    
    def analyze_temporal_changes(self, 
                               mining_areas_before: gpd.GeoDataFrame,
                               mining_areas_after: gpd.GeoDataFrame) -> Dict:
        """
        Analyze temporal changes in mining areas.
        
        Args:
            mining_areas_before: GeoDataFrame with mining areas before
            mining_areas_after: GeoDataFrame with mining areas after
            
        Returns:
            Dictionary with temporal change analysis
        """
        try:
            results = {}
            
            # Basic statistics
            results['areas_before'] = len(mining_areas_before)
            results['areas_after'] = len(mining_areas_after)
            results['area_change'] = len(mining_areas_after) - len(mining_areas_before)
            
            # Area statistics
            area_before = mining_areas_before.geometry.area.sum()
            area_after = mining_areas_after.geometry.area.sum()
            
            results['total_area_before_m2'] = area_before
            results['total_area_after_m2'] = area_after
            results['total_area_change_m2'] = area_after - area_before
            results['total_area_change_percent'] = ((area_after - area_before) / area_before * 100) if area_before > 0 else 0
            
            # Calculate overlap
            if len(mining_areas_before) > 0 and len(mining_areas_after) > 0:
                # Simple overlap calculation (can be improved)
                total_overlap = 0
                for _, area_before in mining_areas_before.iterrows():
                    for _, area_after in mining_areas_after.iterrows():
                        if area_before.geometry.intersects(area_after.geometry):
                            overlap = area_before.geometry.intersection(area_after.geometry).area
                            total_overlap += overlap
                
                results['total_overlap_m2'] = total_overlap
                results['overlap_percent'] = (total_overlap / area_before * 100) if area_before > 0 else 0
            
            logger.info("Temporal change analysis completed")
            return results
            
        except Exception as e:
            logger.error(f"Error analyzing temporal changes: {e}")
            return {}
    
    def generate_spatial_report(self, 
                              mining_areas: gpd.GeoDataFrame,
                              output_path: str = None) -> Dict:
        """
        Generate a comprehensive spatial analysis report.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            output_path: Optional path to save report
            
        Returns:
            Spatial analysis report
        """
        try:
            # Perform all analyses
            distribution = self.analyze_mining_distribution(mining_areas)
            clustering = self.analyze_clustering(mining_areas)
            proximity = self.calculate_proximity_metrics(mining_areas)
            fragmentation = self.calculate_fragmentation_index(mining_areas)
            
            # Compile report
            report = {
                'distribution_analysis': distribution,
                'clustering_analysis': clustering,
                'proximity_analysis': proximity,
                'fragmentation_index': fragmentation,
                'summary': {
                    'total_areas': distribution.get('total_areas', 0),
                    'total_area_ha': distribution.get('total_area_ha', 0),
                    'n_clusters': clustering.get('n_clusters', 0),
                    'fragmentation_index': fragmentation
                }
            }
            
            # Save report if output path provided
            if output_path:
                self._save_report(report, output_path)
            
            logger.info("Spatial analysis report generated successfully")
            return report
            
        except Exception as e:
            logger.error(f"Error generating spatial report: {e}")
            return {}
    
    def _save_report(self, report: Dict, output_path: str):
        """
        Save spatial analysis report to file.
        
        Args:
            report: Report data
            output_path: Output file path
        """
        try:
            import json
            from pathlib import Path
            
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            logger.info(f"Spatial analysis report saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving spatial report: {e}")

