"""
3D Visualization Module

Provides 3D visualization capabilities for mining areas using various
rendering engines including PyVista, VTK, and web-based solutions.
"""

import logging
from typing import List, Dict, Optional, Tuple, Union
import numpy as np
import rasterio
from rasterio.mask import mask
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
import pyvista as pv
import vtk
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class Visualizer3D:
    """
    Main class for 3D visualization of mining areas.
    """
    
    def __init__(self, output_dir: str = "output/visualizations"):
        """
        Initialize the 3D visualizer.
        
        Args:
            output_dir: Directory to save visualization outputs
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize PyVista
        pv.set_plot_theme("document")
        
    def create_mining_scene(self, 
                           dem_path: str,
                           mining_areas: gpd.GeoDataFrame,
                           satellite_image: Optional[str] = None,
                           output_path: Optional[str] = None,
                           show_volume: bool = True,
                           show_depth: bool = True) -> pv.Plotter:
        """
        Create 3D scene of mining areas.
        
        Args:
            dem_path: Path to DEM file
            mining_areas: GeoDataFrame with mining area polygons
            satellite_image: Path to satellite image for texture
            output_path: Path to save visualization
            show_volume: Whether to show volume information
            show_depth: Whether to show depth information
            
        Returns:
            PyVista plotter object
        """
        try:
            # Create plotter
            plotter = pv.Plotter()
            
            # Load DEM data
            with rasterio.open(dem_path) as src:
                dem_data = src.read(1)
                transform = src.transform
                crs = src.crs
                
                # Create coordinate arrays
                x_coords = np.linspace(src.bounds.left, src.bounds.right, src.width)
                y_coords = np.linspace(src.bounds.bottom, src.bounds.top, src.height)
                X, Y = np.meshgrid(x_coords, y_coords)
                
                # Create surface mesh
                surface = pv.StructuredGrid(X, Y, dem_data)
                
                # Add surface to plotter
                plotter.add_mesh(surface, 
                               scalars=dem_data,
                               cmap='terrain',
                               show_scalar_bar=True,
                               scalar_bar_args={'title': 'Elevation (m)'})
            
            # Add mining areas
            for idx, row in mining_areas.iterrows():
                mining_mesh = self._create_mining_area_mesh(
                    row.geometry, dem_data, transform, crs
                )
                
                if mining_mesh is not None:
                    # Color by depth or volume
                    if show_depth:
                        scalars = self._calculate_depth_values(mining_mesh, dem_data, transform)
                        cmap = 'Reds'
                        title = 'Depth (m)'
                    else:
                        scalars = None
                        cmap = 'red'
                        title = 'Mining Area'
                    
                    plotter.add_mesh(mining_mesh,
                                   scalars=scalars,
                                   cmap=cmap,
                                   opacity=0.7,
                                   show_scalar_bar=show_depth,
                                   scalar_bar_args={'title': title})
            
            # Add satellite image as texture if provided
            if satellite_image:
                self._add_satellite_texture(plotter, satellite_image, dem_data, transform)
            
            # Set up camera and lighting
            plotter.camera_position = 'iso'
            plotter.add_light(pv.Light(position=(0, 0, 1000), focal_point=(0, 0, 0)))
            
            # Add title and labels
            plotter.add_title("3D Mining Area Visualization")
            plotter.add_axes()
            
            # Save if output path provided
            if output_path:
                plotter.screenshot(output_path)
                logger.info(f"3D visualization saved to: {output_path}")
            
            return plotter
            
        except Exception as e:
            logger.error(f"Error creating 3D scene: {e}")
            return None
    
    def _create_mining_area_mesh(self, 
                                 geometry: Polygon,
                                 dem_data: np.ndarray,
                                 transform: rasterio.transform.Affine,
                                 crs: rasterio.crs.CRS) -> Optional[pv.PolyData]:
        """
        Create 3D mesh for mining area.
        
        Args:
            geometry: Mining area polygon
            dem_data: DEM data array
            transform: Raster transform
            crs: Coordinate reference system
            
        Returns:
            PyVista mesh or None
        """
        try:
            # Extract DEM data for mining area
            with rasterio.open("temp_dem.tif", 'w', 
                             driver='GTiff', width=dem_data.shape[1], 
                             height=dem_data.shape[0], count=1, 
                             dtype=dem_data.dtype, crs=crs, transform=transform) as temp_src:
                temp_src.write(dem_data, 1)
            
            with rasterio.open("temp_dem.tif") as src:
                dem_masked, _ = mask(src, [geometry], crop=True)
                dem_masked = dem_masked[0]
            
            # Remove temporary file
            Path("temp_dem.tif").unlink()
            
            if np.all(np.isnan(dem_masked)):
                return None
            
            # Create mesh from masked DEM
            # This is a simplified version - in practice, you'd create a proper 3D mesh
            points = []
            faces = []
            
            # Get valid data bounds
            valid_mask = ~np.isnan(dem_masked)
            if not np.any(valid_mask):
                return None
            
            # Create points and faces for the mesh
            # This is a placeholder - you'd implement proper mesh generation
            return pv.PolyData()
            
        except Exception as e:
            logger.error(f"Error creating mining area mesh: {e}")
            return None
    
    def _calculate_depth_values(self, 
                               mesh: pv.PolyData,
                               dem_data: np.ndarray,
                               transform: rasterio.transform.Affine) -> np.ndarray:
        """
        Calculate depth values for mining area mesh.
        
        Args:
            mesh: Mining area mesh
            dem_data: DEM data array
            transform: Raster transform
            
        Returns:
            Array of depth values
        """
        # This is a placeholder - you'd implement proper depth calculation
        return np.array([])
    
    def _add_satellite_texture(self, 
                               plotter: pv.Plotter,
                               satellite_image: str,
                               dem_data: np.ndarray,
                               transform: rasterio.transform.Affine):
        """
        Add satellite image as texture to the 3D scene.
        
        Args:
            plotter: PyVista plotter
            satellite_image: Path to satellite image
            dem_data: DEM data array
            transform: Raster transform
        """
        try:
            # Load satellite image
            with rasterio.open(satellite_image) as src:
                image_data = src.read()
                
                # Ensure image has 3 bands (RGB)
                if image_data.shape[0] >= 3:
                    rgb_data = image_data[:3]
                    rgb_data = np.transpose(rgb_data, (1, 2, 0))
                    
                    # Normalize to 0-1 range
                    rgb_data = rgb_data.astype(np.float32) / 255.0
                    
                    # Add texture to plotter
                    # This is a simplified version - you'd implement proper texture mapping
                    pass
                    
        except Exception as e:
            logger.error(f"Error adding satellite texture: {e}")
    
    def export_to_gltf(self, 
                       plotter: pv.Plotter,
                       output_path: str) -> bool:
        """
        Export 3D scene to GLTF format.
        
        Args:
            plotter: PyVista plotter
            output_path: Path to save GLTF file
            
        Returns:
            Success status
        """
        try:
            # Export to GLTF
            plotter.export_gltf(output_path)
            logger.info(f"3D scene exported to GLTF: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting to GLTF: {e}")
            return False
    
    def export_to_obj(self, 
                      plotter: pv.Plotter,
                      output_path: str) -> bool:
        """
        Export 3D scene to OBJ format.
        
        Args:
            plotter: PyVista plotter
            output_path: Path to save OBJ file
            
        Returns:
            Success status
        """
        try:
            # Export to OBJ
            plotter.export_obj(output_path)
            logger.info(f"3D scene exported to OBJ: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting to OBJ: {e}")
            return False
    
    def create_animation(self, 
                         dem_path: str,
                         mining_areas: gpd.GeoDataFrame,
                         output_path: str,
                         frames: int = 60,
                         duration: float = 5.0) -> bool:
        """
        Create animated 3D visualization.
        
        Args:
            dem_path: Path to DEM file
            mining_areas: GeoDataFrame with mining area polygons
            output_path: Path to save animation
            frames: Number of frames
            duration: Animation duration in seconds
            
        Returns:
            Success status
        """
        try:
            # Create plotter
            plotter = pv.Plotter()
            
            # Create scene
            scene = self.create_mining_scene(dem_path, mining_areas)
            
            if scene is None:
                return False
            
            # Set up animation
            plotter.open_gif(output_path, fps=frames/duration)
            
            # Animate camera rotation
            for i in range(frames):
                angle = 2 * np.pi * i / frames
                plotter.camera_position = [
                    np.cos(angle) * 1000,
                    np.sin(angle) * 1000,
                    500
                ]
                plotter.write_frame()
            
            plotter.close()
            logger.info(f"Animation saved to: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating animation: {e}")
            return False
    
    def create_cross_section(self, 
                            dem_path: str,
                            mining_areas: gpd.GeoDataFrame,
                            start_point: Tuple[float, float],
                            end_point: Tuple[float, float],
                            output_path: Optional[str] = None) -> Dict:
        """
        Create cross-section visualization.
        
        Args:
            dem_path: Path to DEM file
            mining_areas: GeoDataFrame with mining area polygons
            start_point: Start point for cross-section
            end_point: End point for cross-section
            output_path: Path to save cross-section
            
        Returns:
            Cross-section data
        """
        try:
            # Load DEM data
            with rasterio.open(dem_path) as src:
                dem_data = src.read(1)
                transform = src.transform
                
                # Create cross-section line
                x_coords = np.linspace(start_point[0], end_point[0], 100)
                y_coords = np.linspace(start_point[1], end_point[1], 100)
                
                # Sample elevation values
                elevations = []
                for x, y in zip(x_coords, y_coords):
                    row, col = src.index(x, y)
                    elevation = dem_data[row, col]
                    elevations.append(elevation)
                
                # Calculate distances
                distances = np.sqrt((x_coords - start_point[0])**2 + 
                                   (y_coords - start_point[1])**2)
                
                # Create cross-section data
                cross_section = {
                    'distances': distances.tolist(),
                    'elevations': elevations,
                    'start_point': start_point,
                    'end_point': end_point
                }
                
                # Save if output path provided
                if output_path:
                    with open(output_path, 'w') as f:
                        json.dump(cross_section, f, indent=2)
                
                logger.info(f"Cross-section created")
                return cross_section
                
        except Exception as e:
            logger.error(f"Error creating cross-section: {e}")
            return {}
    
    def create_volume_visualization(self, 
                                   volume_data: Dict,
                                   output_path: Optional[str] = None) -> pv.Plotter:
        """
        Create 3D visualization of volume data.
        
        Args:
            volume_data: Volume calculation results
            output_path: Path to save visualization
            
        Returns:
            PyVista plotter
        """
        try:
            # Create plotter
            plotter = pv.Plotter()
            
            # Add volume information as text
            for key, data in volume_data.items():
                if key != 'summary':
                    # Create text for volume information
                    text = f"Volume: {data['volume_m3']:.2f} m³"
                    plotter.add_text(text, position='upper_left')
            
            # Add summary information
            if 'summary' in volume_data:
                summary = volume_data['summary']
                summary_text = f"Total Volume: {summary['total_volume_m3']:.2f} m³"
                plotter.add_text(summary_text, position='upper_right')
            
            # Save if output path provided
            if output_path:
                plotter.screenshot(output_path)
            
            logger.info("Volume visualization created")
            return plotter
            
        except Exception as e:
            logger.error(f"Error creating volume visualization: {e}")
            return None

