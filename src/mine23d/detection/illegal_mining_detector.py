"""
Illegal Mining Detection Module

Detects illegal mining activities outside authorized areas
and provides compliance analysis.
"""

import logging
from typing import List, Dict, Optional, Tuple
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
import numpy as np

logger = logging.getLogger(__name__)


class IllegalMiningDetector:
    """
    Detects illegal mining activities and provides compliance analysis.
    """
    
    def __init__(self):
        """Initialize the illegal mining detector."""
        pass
    
    def detect_illegal_mining(self, 
                             detected_areas: gpd.GeoDataFrame,
                             authorized_areas: gpd.GeoDataFrame,
                             buffer_distance: float = 0.0) -> gpd.GeoDataFrame:
        """
        Detect illegal mining areas outside authorized zones.
        
        Args:
            detected_areas: GeoDataFrame with detected mining areas
            authorized_areas: GeoDataFrame with authorized mining areas
            buffer_distance: Buffer distance around authorized areas (meters)
            
        Returns:
            GeoDataFrame with illegal mining areas
        """
        try:
            illegal_areas = []
            
            # Create buffered authorized areas if buffer distance > 0
            if buffer_distance > 0:
                authorized_buffered = authorized_areas.copy()
                authorized_buffered['geometry'] = authorized_areas.geometry.buffer(buffer_distance)
            else:
                authorized_buffered = authorized_areas
            
            # Check each detected area
            for idx, detected_area in detected_areas.iterrows():
                is_legal = False
                overlapping_auth_area = None
                
                # Check if area intersects with any authorized area
                for auth_idx, auth_area in authorized_buffered.iterrows():
                    if detected_area.geometry.intersects(auth_area.geometry):
                        is_legal = True
                        overlapping_auth_area = auth_idx
                        break
                
                if not is_legal:
                    # This is an illegal mining area
                    illegal_area = detected_area.copy()
                    illegal_area['illegal_type'] = 'outside_authorized_area'
                    illegal_area['overlapping_auth_area'] = None
                    illegal_areas.append(illegal_area)
                else:
                    # Check if area extends beyond authorized boundaries
                    if overlapping_auth_area is not None:
                        auth_geom = authorized_areas.iloc[overlapping_auth_area].geometry
                        if not detected_area.geometry.within(auth_geom):
                            # Area extends beyond authorized boundary
                            illegal_area = detected_area.copy()
                            illegal_area['illegal_type'] = 'extends_beyond_authorized'
                            illegal_area['overlapping_auth_area'] = overlapping_auth_area
                            illegal_areas.append(illegal_area)
            
            if illegal_areas:
                illegal_gdf = gpd.GeoDataFrame(illegal_areas)
                logger.info(f"Detected {len(illegal_gdf)} illegal mining areas")
                return illegal_gdf
            else:
                logger.info("No illegal mining areas detected")
                return gpd.GeoDataFrame()
                
        except Exception as e:
            logger.error(f"Error detecting illegal mining: {e}")
            return gpd.GeoDataFrame()
    
    def analyze_compliance(self, 
                          detected_areas: gpd.GeoDataFrame,
                          authorized_areas: gpd.GeoDataFrame) -> Dict:
        """
        Analyze compliance with authorized mining areas.
        
        Args:
            detected_areas: GeoDataFrame with detected mining areas
            authorized_areas: GeoDataFrame with authorized mining areas
            
        Returns:
            Compliance analysis results
        """
        try:
            results = {}
            
            # Basic statistics
            total_detected = len(detected_areas)
            total_authorized = len(authorized_areas)
            
            results['total_detected_areas'] = total_detected
            results['total_authorized_areas'] = total_authorized
            
            if total_detected == 0:
                results['compliance_rate'] = 1.0
                results['illegal_areas_count'] = 0
                results['legal_areas_count'] = 0
                return results
            
            # Detect illegal areas
            illegal_areas = self.detect_illegal_mining(detected_areas, authorized_areas)
            
            # Calculate compliance metrics
            illegal_count = len(illegal_areas)
            legal_count = total_detected - illegal_count
            
            results['illegal_areas_count'] = illegal_count
            results['legal_areas_count'] = legal_count
            results['compliance_rate'] = legal_count / total_detected
            
            # Area-based compliance
            if total_detected > 0:
                total_detected_area = detected_areas.geometry.area.sum()
                illegal_area = illegal_areas.geometry.area.sum() if len(illegal_areas) > 0 else 0
                legal_area = total_detected_area - illegal_area
                
                results['total_detected_area_m2'] = total_detected_area
                results['illegal_area_m2'] = illegal_area
                results['legal_area_m2'] = legal_area
                results['area_compliance_rate'] = legal_area / total_detected_area if total_detected_area > 0 else 0
            
            # Illegal area breakdown by type
            if len(illegal_areas) > 0:
                illegal_types = illegal_areas['illegal_type'].value_counts().to_dict()
                results['illegal_types'] = illegal_types
            
            logger.info(f"Compliance analysis completed: {results['compliance_rate']:.2%} compliance rate")
            return results
            
        except Exception as e:
            logger.error(f"Error analyzing compliance: {e}")
            return {}
    
    def generate_compliance_report(self, 
                                 detected_areas: gpd.GeoDataFrame,
                                 authorized_areas: gpd.GeoDataFrame,
                                 output_path: str = None) -> Dict:
        """
        Generate a comprehensive compliance report.
        
        Args:
            detected_areas: GeoDataFrame with detected mining areas
            authorized_areas: GeoDataFrame with authorized mining areas
            output_path: Optional path to save report
            
        Returns:
            Compliance report data
        """
        try:
            # Perform compliance analysis
            compliance_data = self.analyze_compliance(detected_areas, authorized_areas)
            
            # Detect illegal areas
            illegal_areas = self.detect_illegal_mining(detected_areas, authorized_areas)
            
            # Generate report
            report = {
                'summary': compliance_data,
                'illegal_areas': illegal_areas.to_dict('records') if len(illegal_areas) > 0 else [],
                'recommendations': self._generate_recommendations(compliance_data)
            }
            
            # Save report if output path provided
            if output_path:
                self._save_report(report, output_path)
            
            logger.info("Compliance report generated successfully")
            return report
            
        except Exception as e:
            logger.error(f"Error generating compliance report: {e}")
            return {}
    
    def _generate_recommendations(self, compliance_data: Dict) -> List[str]:
        """
        Generate recommendations based on compliance analysis.
        
        Args:
            compliance_data: Compliance analysis results
            
        Returns:
            List of recommendations
        """
        recommendations = []
        
        compliance_rate = compliance_data.get('compliance_rate', 0)
        illegal_count = compliance_data.get('illegal_areas_count', 0)
        
        if compliance_rate < 0.8:
            recommendations.append("High number of illegal mining activities detected. Immediate enforcement action required.")
        
        if illegal_count > 10:
            recommendations.append("Consider implementing stricter monitoring and enforcement measures.")
        
        if compliance_rate < 0.5:
            recommendations.append("Critical compliance issues detected. Review and update mining regulations.")
        
        if compliance_rate >= 0.9:
            recommendations.append("Good compliance rate. Continue current monitoring practices.")
        
        return recommendations
    
    def _save_report(self, report: Dict, output_path: str):
        """
        Save compliance report to file.
        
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
            
            logger.info(f"Compliance report saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving compliance report: {e}")

