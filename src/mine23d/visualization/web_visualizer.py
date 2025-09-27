"""
Web-based Visualization Module

Provides web-based visualization capabilities using
Leaflet, Plotly, and other web technologies.
"""

import logging
from typing import List, Dict, Optional, Any
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class WebVisualizer:
    """
    Creates web-based visualizations for mining data.
    """
    
    def __init__(self, output_dir: str = "output/web_visualizations"):
        """
        Initialize the web visualizer.
        
        Args:
            output_dir: Directory to save web visualizations
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def create_leaflet_map(self, 
                          mining_areas: Any,
                          output_path: str = None) -> str:
        """
        Create a Leaflet map visualization.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            output_path: Path to save HTML file
            
        Returns:
            Path to created HTML file
        """
        try:
            if output_path is None:
                output_path = self.output_dir / "mining_map.html"
            
            # Convert to GeoJSON
            geojson_data = mining_areas.to_json()
            
            # Create HTML template
            html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Mining Areas Map</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
    <style>
        #map {{ height: 600px; }}
        .info {{ padding: 6px 8px; font: 14px/16px Arial, Helvetica, sans-serif; background: white; background: rgba(255,255,255,0.8); box-shadow: 0 0 15px rgba(0,0,0,0.2); border-radius: 5px; }}
    </style>
</head>
<body>
    <h1>Mining Areas Visualization</h1>
    <div id="map"></div>
    
    <script>
        // Initialize map
        var map = L.map('map').setView([0, 0], 2);
        
        // Add tile layer
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '© OpenStreetMap contributors'
        }}).addTo(map);
        
        // Add mining areas
        var miningData = {geojson_data};
        
        L.geoJSON(miningData, {{
            style: function(feature) {{
                return {{
                    color: 'red',
                    fillColor: 'red',
                    fillOpacity: 0.5,
                    weight: 2
                }};
            }},
            onEachFeature: function(feature, layer) {{
                layer.bindPopup('<b>Mining Area</b><br>Area: ' + feature.properties.area_m2 + ' m²');
            }}
        }}).addTo(map);
        
        // Fit map to data bounds
        map.fitBounds(L.geoJSON(miningData).getBounds());
    </script>
</body>
</html>
"""
            
            # Save HTML file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"Leaflet map created: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error creating Leaflet map: {e}")
            return None
    
    def create_plotly_3d_scatter(self, 
                                mining_areas: Any,
                                dem_data: Any = None,
                                output_path: str = None) -> str:
        """
        Create a 3D scatter plot using Plotly.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            dem_data: Optional DEM data for elevation
            output_path: Path to save HTML file
            
        Returns:
            Path to created HTML file
        """
        try:
            if output_path is None:
                output_path = self.output_dir / "mining_3d_scatter.html"
            
            # Extract coordinates and areas
            centroids = mining_areas.geometry.centroid
            x_coords = centroids.x.tolist()
            y_coords = centroids.y.tolist()
            areas = mining_areas.geometry.area.tolist()
            
            # Create 3D scatter plot data
            plot_data = {
                'x': x_coords,
                'y': y_coords,
                'z': [0] * len(x_coords),  # Place on ground level
                'text': [f'Area: {area:.0f} m²' for area in areas],
                'mode': 'markers',
                'marker': {
                    'size': [min(20, max(5, area/1000)) for area in areas],
                    'color': areas,
                    'colorscale': 'Reds',
                    'showscale': True,
                    'colorbar': {'title': 'Area (m²)'}
                },
                'type': 'scatter3d'
            }
            
            # Create HTML template
            html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>3D Mining Areas Scatter Plot</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        #plot {{ width: 100%; height: 600px; }}
    </style>
</head>
<body>
    <h1>3D Mining Areas Scatter Plot</h1>
    <div id="plot"></div>
    
    <script>
        var data = [{json.dumps(plot_data)}];
        
        var layout = {{
            title: 'Mining Areas Distribution',
            scene: {{
                xaxis: {{ title: 'Longitude' }},
                yaxis: {{ title: 'Latitude' }},
                zaxis: {{ title: 'Elevation' }}
            }},
            margin: {{ l: 0, r: 0, b: 0, t: 40 }}
        }};
        
        Plotly.newPlot('plot', data, layout);
    </script>
</body>
</html>
"""
            
            # Save HTML file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"3D scatter plot created: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error creating 3D scatter plot: {e}")
            return None
    
    def create_dashboard(self, 
                        mining_areas: Any,
                        analysis_results: Dict = None,
                        output_path: str = None) -> str:
        """
        Create a comprehensive dashboard.
        
        Args:
            mining_areas: GeoDataFrame with mining area polygons
            analysis_results: Optional analysis results
            output_path: Path to save HTML file
            
        Returns:
            Path to created HTML file
        """
        try:
            if output_path is None:
                output_path = self.output_dir / "mining_dashboard.html"
            
            # Basic statistics
            total_areas = len(mining_areas)
            total_area = mining_areas.geometry.area.sum()
            
            # Create dashboard HTML
            html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Mining Analysis Dashboard</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .dashboard {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
        .panel {{ border: 1px solid #ccc; padding: 15px; border-radius: 5px; }}
        #map {{ height: 400px; }}
        #chart {{ height: 400px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }}
        .stat-card {{ background: #f5f5f5; padding: 15px; border-radius: 5px; text-align: center; }}
    </style>
</head>
<body>
    <h1>Mining Analysis Dashboard</h1>
    
    <div class="stats">
        <div class="stat-card">
            <h3>Total Areas</h3>
            <p style="font-size: 24px; font-weight: bold;">{total_areas}</p>
        </div>
        <div class="stat-card">
            <h3>Total Area</h3>
            <p style="font-size: 24px; font-weight: bold;">{total_area/10000:.1f} ha</p>
        </div>
    </div>
    
    <div class="dashboard">
        <div class="panel">
            <h3>Map View</h3>
            <div id="map"></div>
        </div>
        <div class="panel">
            <h3>Area Distribution</h3>
            <div id="chart"></div>
        </div>
    </div>
    
    <script>
        // Map
        var map = L.map('map').setView([0, 0], 2);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '© OpenStreetMap contributors'
        }}).addTo(map);
        
        // Add mining areas to map
        var miningData = {mining_areas.to_json()};
        L.geoJSON(miningData, {{
            style: function(feature) {{
                return {{
                    color: 'red',
                    fillColor: 'red',
                    fillOpacity: 0.5,
                    weight: 2
                }};
            }},
            onEachFeature: function(feature, layer) {{
                layer.bindPopup('<b>Mining Area</b><br>Area: ' + feature.properties.area_m2 + ' m²');
            }}
        }}).addTo(map);
        
        // Chart
        var areas = {mining_areas.geometry.area.tolist()};
        var chartData = [{{
            x: areas,
            type: 'histogram',
            nbinsx: 20
        }}];
        
        var chartLayout = {{
            title: 'Area Distribution',
            xaxis: {{ title: 'Area (m²)' }},
            yaxis: {{ title: 'Count' }}
        }};
        
        Plotly.newPlot('chart', chartData, chartLayout);
        
        // Fit map to data bounds
        map.fitBounds(L.geoJSON(miningData).getBounds());
    </script>
</body>
</html>
"""
            
            # Save HTML file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"Dashboard created: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error creating dashboard: {e}")
            return None

