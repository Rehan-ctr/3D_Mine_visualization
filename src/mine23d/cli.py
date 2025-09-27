#!/usr/bin/env python3
"""
Command Line Interface for Open Crust Mining Activity Detection Tool

Provides command-line access to all major functionality.
"""

import click
import logging
from pathlib import Path
from typing import Optional
import json

# Lazy imports inside commands to avoid heavy dependencies at CLI startup

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version="1.0.0-alpha")
def cli():
    """Open Crust Mining Activity Detection and 3D Visualization Tool"""
    pass


@cli.command()
@click.option('--image-path', required=True, help='Path to satellite image')
@click.option('--method', default='random_forest', 
              type=click.Choice(['random_forest', 'cnn', 'threshold']),
              help='Detection method')
@click.option('--output', help='Output path for detection results')
@click.option('--model-path', help='Path to pre-trained model')
def detect(image_path: str, method: str, output: Optional[str], model_path: Optional[str]):
    """Detect mining areas in satellite imagery."""
    try:
        # Lazy import
        from .detection import MiningDetector
        # Initialize detector
        detector = MiningDetector()
        
        # Load model if provided
        if model_path:
            detector.load_model(model_path, method)
        
        # Detect mining areas
        click.echo(f"Detecting mining areas using {method} method...")
        mining_areas = detector.detect_mining_areas(image_path, method, output)
        
        if not mining_areas.empty:
            click.echo(f"Detected {len(mining_areas)} mining areas")
            click.echo(f"Total area: {mining_areas.geometry.area.sum():.2f} m²")
            
            if output:
                click.echo(f"Results saved to: {output}")
        else:
            click.echo("No mining areas detected")
            
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--dem-path', required=True, help='Path to DEM file')
@click.option('--mining-areas', required=True, help='Path to mining areas GeoJSON')
@click.option('--method', default='simpson',
              type=click.Choice(['simpson', 'trapezoidal', 'grid', 'contour']),
              help='Volume calculation method')
@click.option('--output', help='Output path for volume results')
@click.option('--reference-elevation', type=float, help='Reference elevation for volume calculation')
def calculate_volume(dem_path: str, mining_areas: str, method: str, 
                    output: Optional[str], reference_elevation: Optional[float]):
    """Calculate mining volumes."""
    try:
        import geopandas as gpd
        from .analysis import VolumeCalculator
        
        # Load mining areas
        mining_areas_gdf = gpd.read_file(mining_areas)
        
        # Initialize calculator
        calculator = VolumeCalculator()
        
        # Calculate volumes
        click.echo(f"Calculating volumes using {method} method...")
        volumes = calculator.calculate_volume(dem_path, mining_areas_gdf, method, 
                                            reference_elevation, output)
        
        if volumes:
            summary = volumes.get('summary', {})
            click.echo(f"Total volume: {summary.get('total_volume_m3', 0):.2f} m³")
            click.echo(f"Total area: {summary.get('total_area_m2', 0):.2f} m²")
            click.echo(f"Average depth: {summary.get('average_depth', 0):.2f} m")
            
            if output:
                click.echo(f"Results saved to: {output}")
        else:
            click.echo("No volume data calculated")
            
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--dem-path', required=True, help='Path to DEM file')
@click.option('--mining-areas', required=True, help='Path to mining areas GeoJSON')
@click.option('--output', help='Output path for 3D visualization')
@click.option('--satellite-image', help='Path to satellite image for texture')
def visualize_3d(dem_path: str, mining_areas: str, output: Optional[str], 
                satellite_image: Optional[str]):
    """Create 3D visualization of mining areas."""
    try:
        import geopandas as gpd
        from .visualization import Visualizer3D
        
        # Load mining areas
        mining_areas_gdf = gpd.read_file(mining_areas)
        
        # Initialize visualizer
        visualizer = Visualizer3D()
        
        # Create 3D scene
        click.echo("Creating 3D visualization...")
        plotter = visualizer.create_mining_scene(dem_path, mining_areas_gdf, 
                                               satellite_image, output)
        
        if plotter:
            click.echo("3D visualization created successfully")
            if output:
                click.echo(f"Visualization saved to: {output}")
        else:
            click.echo("Failed to create 3D visualization")
            
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--host', default='0.0.0.0', help='Host address')
@click.option('--port', default=8000, help='Port number')
@click.option('--app-type', default='flask',
              type=click.Choice(['flask', 'fastapi']),
              help='Web framework type')
@click.option('--debug', is_flag=True, help='Debug mode')
def web(host: str, port: int, app_type: str, debug: bool):
    """Start web application."""
    try:
        # Lazy import
        from .web_interface import WebApp
        # Initialize web app
        web_app = WebApp(app_type=app_type, host=host, port=port, debug=debug)
        
        click.echo(f"Starting {app_type} web application on {host}:{port}")
        web_app.run()
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--image-path', required=True, help='Path to satellite image')
@click.option('--dem-path', required=True, help='Path to DEM file')
@click.option('--output-dir', default='output', help='Output directory')
@click.option('--method', default='random_forest', help='Detection method')
def full_analysis(image_path: str, dem_path: str, output_dir: str, method: str):
    """Run complete mining analysis pipeline."""
    try:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Lazy imports
        from .detection import MiningDetector
        from .analysis import VolumeCalculator
        from .visualization import Visualizer3D

        # Step 1: Detect mining areas
        click.echo("Step 1: Detecting mining areas...")
        detector = MiningDetector()
        mining_areas = detector.detect_mining_areas(
            image_path, method, 
            str(output_path / 'mining_areas.geojson')
        )
        
        if mining_areas.empty:
            click.echo("No mining areas detected")
            return
        
        click.echo(f"Detected {len(mining_areas)} mining areas")
        
        # Step 2: Calculate volumes
        click.echo("Step 2: Calculating volumes...")
        calculator = VolumeCalculator()
        volumes = calculator.calculate_volume(
            dem_path, mining_areas, 'simpson',
            output_path=str(output_path / 'volumes.geojson')
        )
        
        if volumes:
            summary = volumes.get('summary', {})
            click.echo(f"Total volume: {summary.get('total_volume_m3', 0):.2f} m³")
        
        # Step 3: Create 3D visualization
        click.echo("Step 3: Creating 3D visualization...")
        visualizer = Visualizer3D(str(output_path / 'visualizations'))
        plotter = visualizer.create_mining_scene(
            dem_path, mining_areas,
            str(output_path / '3d_visualization.png')
        )
        
        if plotter:
            click.echo("3D visualization created")
        
        click.echo(f"Analysis complete. Results saved to: {output_path}")
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--config', help='Path to configuration file')
def config(config: Optional[str]):
    """Show or update configuration."""
    try:
        if config:
            # Load configuration from file
            with open(config, 'r') as f:
                config_data = json.load(f)
            click.echo(f"Configuration loaded from: {config}")
        else:
            # Show default configuration
            config_data = {
                "detection": {
                    "method": "random_forest",
                    "threshold": 0.5
                },
                "volume_calculation": {
                    "method": "simpson",
                    "reference_elevation": None
                },
                "visualization": {
                    "output_format": "png",
                    "resolution": 1920
                }
            }
        
        click.echo("Current configuration:")
        click.echo(json.dumps(config_data, indent=2))
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


def main():
    """Main entry point."""
    cli()


if __name__ == '__main__':
    main()
