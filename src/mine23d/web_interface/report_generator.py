"""
Report Generation Module

Generates comprehensive reports for mining analysis results
in various formats (PDF, HTML, DOCX).
"""

import logging
from typing import List, Dict, Optional, Any
import json
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generates reports for mining analysis results.
    """
    
    def __init__(self, output_dir: str = "output/reports"):
        """
        Initialize the report generator.
        
        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def generate_html_report(self, 
                           mining_areas: Any,
                           analysis_results: Dict = None,
                           output_path: str = None) -> str:
        """
        Generate an HTML report.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            analysis_results: Optional analysis results
            output_path: Path to save HTML file
            
        Returns:
            Path to created HTML file
        """
        try:
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = self.output_dir / f"mining_report_{timestamp}.html"
            
            # Basic statistics
            total_areas = len(mining_areas)
            total_area = mining_areas.geometry.area.sum()
            
            # Create HTML report
            html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Mining Analysis Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
        .header {{ background: #f4f4f4; padding: 20px; border-radius: 5px; margin-bottom: 20px; }}
        .section {{ margin-bottom: 30px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }}
        .stat-card {{ background: #e9e9e9; padding: 15px; border-radius: 5px; text-align: center; }}
        .stat-value {{ font-size: 24px; font-weight: bold; color: #333; }}
        .stat-label {{ font-size: 14px; color: #666; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        .map-container {{ height: 400px; border: 1px solid #ccc; border-radius: 5px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Mining Analysis Report</h1>
        <p>Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
    </div>
    
    <div class="section">
        <h2>Executive Summary</h2>
        <p>This report presents the results of mining area detection and analysis. 
        A total of {total_areas} mining areas were detected, covering an area of 
        {total_area/10000:.2f} hectares.</p>
    </div>
    
    <div class="section">
        <h2>Key Statistics</h2>
        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">{total_areas}</div>
                <div class="stat-label">Total Mining Areas</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{total_area/10000:.1f}</div>
                <div class="stat-label">Total Area (ha)</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{total_area/1000000:.2f}</div>
                <div class="stat-label">Total Area (km²)</div>
            </div>
        </div>
    </div>
    
    <div class="section">
        <h2>Area Distribution</h2>
        <table>
            <tr>
                <th>Area Range (m²)</th>
                <th>Count</th>
                <th>Percentage</th>
            </tr>
"""
            
            # Add area distribution table
            if total_areas > 0:
                areas = mining_areas.geometry.area
                ranges = [
                    (0, 1000, "0-1,000"),
                    (1000, 10000, "1,000-10,000"),
                    (10000, 100000, "10,000-100,000"),
                    (100000, float('inf'), ">100,000")
                ]
                
                for min_area, max_area, label in ranges:
                    if max_area == float('inf'):
                        count = len(areas[areas >= min_area])
                    else:
                        count = len(areas[(areas >= min_area) & (areas < max_area)])
                    percentage = (count / total_areas * 100) if total_areas > 0 else 0
                    
                    html_content += f"""
            <tr>
                <td>{label}</td>
                <td>{count}</td>
                <td>{percentage:.1f}%</td>
            </tr>
"""
            
            html_content += """
        </table>
    </div>
"""
            
            # Add analysis results if provided
            if analysis_results:
                html_content += """
    <div class="section">
        <h2>Analysis Results</h2>
"""
                
                for key, value in analysis_results.items():
                    if isinstance(value, dict):
                        html_content += f"""
        <h3>{key.replace('_', ' ').title()}</h3>
        <ul>
"""
                        for sub_key, sub_value in value.items():
                            html_content += f"            <li><strong>{sub_key.replace('_', ' ').title()}:</strong> {sub_value}</li>\n"
                        html_content += "        </ul>\n"
                    else:
                        html_content += f"        <p><strong>{key.replace('_', ' ').title()}:</strong> {value}</p>\n"
                
                html_content += "    </div>\n"
            
            # Add recommendations
            html_content += """
    <div class="section">
        <h2>Recommendations</h2>
        <ul>
            <li>Regular monitoring of mining areas is recommended to track changes over time.</li>
            <li>Consider implementing stricter enforcement measures for areas with high mining activity.</li>
            <li>Further analysis may be needed to assess environmental impact of mining activities.</li>
        </ul>
    </div>
    
    <div class="section">
        <h2>Methodology</h2>
        <p>This analysis was conducted using satellite imagery and machine learning algorithms 
        to detect and delineate mining areas. The results are based on automated detection 
        methods and should be validated with ground truth data for critical applications.</p>
    </div>
</body>
</html>
"""
            
            # Save HTML file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"HTML report generated: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error generating HTML report: {e}")
            return None
    
    def generate_json_report(self, 
                           mining_areas: Any,
                           analysis_results: Dict = None,
                           output_path: str = None) -> str:
        """
        Generate a JSON report.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            analysis_results: Optional analysis results
            output_path: Path to save JSON file
            
        Returns:
            Path to created JSON file
        """
        try:
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = self.output_dir / f"mining_report_{timestamp}.json"
            
            # Create report data
            report_data = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'total_areas': len(mining_areas),
                    'total_area_m2': float(mining_areas.geometry.area.sum()),
                    'total_area_ha': float(mining_areas.geometry.area.sum() / 10000)
                },
                'mining_areas': json.loads(mining_areas.to_json()),
                'analysis_results': analysis_results or {}
            }
            
            # Save JSON file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            logger.info(f"JSON report generated: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error generating JSON report: {e}")
            return None
    
    def generate_summary_report(self, 
                              mining_areas: Any,
                              volume_data: Dict = None,
                              compliance_data: Dict = None,
                              output_path: str = None) -> str:
        """
        Generate a summary report with key metrics.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            volume_data: Optional volume calculation results
            compliance_data: Optional compliance analysis results
            output_path: Path to save report file
            
        Returns:
            Path to created report file
        """
        try:
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = self.output_dir / f"summary_report_{timestamp}.json"
            
            # Calculate basic statistics
            total_areas = len(mining_areas)
            total_area_m2 = float(mining_areas.geometry.area.sum())
            total_area_ha = total_area_m2 / 10000
            
            # Area statistics
            areas = mining_areas.geometry.area
            mean_area = float(areas.mean()) if len(areas) > 0 else 0
            median_area = float(areas.median()) if len(areas) > 0 else 0
            max_area = float(areas.max()) if len(areas) > 0 else 0
            min_area = float(areas.min()) if len(areas) > 0 else 0
            
            # Create summary data
            summary_data = {
                'report_info': {
                    'generated_at': datetime.now().isoformat(),
                    'report_type': 'mining_analysis_summary'
                },
                'mining_statistics': {
                    'total_areas': total_areas,
                    'total_area_m2': total_area_m2,
                    'total_area_ha': total_area_ha,
                    'mean_area_m2': mean_area,
                    'median_area_m2': median_area,
                    'max_area_m2': max_area,
                    'min_area_m2': min_area
                },
                'volume_data': volume_data or {},
                'compliance_data': compliance_data or {}
            }
            
            # Save summary file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(summary_data, f, indent=2, default=str)
            
            logger.info(f"Summary report generated: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error generating summary report: {e}")
            return None

