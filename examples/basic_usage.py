#!/usr/bin/env python3
"""
Basic Usage Example for Open Crust Mining Activity Detection Tool

This example demonstrates the basic workflow for detecting mining areas,
calculating volumes, and creating 3D visualizations.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mine23d import DataAcquisition, MiningDetector, VolumeCalculator, Visualizer3D


def main():
    """Main example function."""
    print("Open Crust Mining Activity Detection Tool - Basic Usage Example")
    print("=" * 60)
    
    # Example data paths (you would replace these with actual paths)
    satellite_image = "data/satellite/sample_image.tif"
    dem_path = "data/dem/sample_dem.tif"
    boundary_layer = "data/boundaries/study_area.geojson"
    
    # Check if example data exists
    if not os.path.exists(satellite_image):
        print(f"Warning: Satellite image not found at {satellite_image}")
        print("Please provide a valid satellite image path")
        return
    
    if not os.path.exists(dem_path):
        print(f"Warning: DEM file not found at {dem_path}")
        print("Please provide a valid DEM file path")
        return
    
    try:
        # Step 1: Data Acquisition and Preprocessing
        print("\n1. Data Acquisition and Preprocessing")
        print("-" * 40)
        
        data_acquisition = DataAcquisition()
        print("✓ Data acquisition module initialized")
        
        # Step 2: Mining Area Detection
        print("\n2. Mining Area Detection")
        print("-" * 40)
        
        detector = MiningDetector()
        print("✓ Mining detector initialized")
        
        # Detect mining areas
        print("Detecting mining areas...")
        mining_areas = detector.detect_mining_areas(
            satellite_image, 
            method="random_forest",
            output_path="output/mining_areas.geojson"
        )
        
        if not mining_areas.empty:
            print(f"✓ Detected {len(mining_areas)} mining areas")
            print(f"  Total area: {mining_areas.geometry.area.sum():.2f} m²")
        else:
            print("⚠ No mining areas detected")
            return
        
        # Step 3: Volume Calculation
        print("\n3. Volume Calculation")
        print("-" * 40)
        
        calculator = VolumeCalculator()
        print("✓ Volume calculator initialized")
        
        # Calculate volumes
        print("Calculating volumes...")
        volumes = calculator.calculate_volume(
            dem_path,
            mining_areas,
            method="simpson",
            output_path="output/volumes.geojson"
        )
        
        if volumes and 'summary' in volumes:
            summary = volumes['summary']
            print(f"✓ Total volume: {summary['total_volume_m3']:.2f} m³")
            print(f"  Total area: {summary['total_area_m2']:.2f} m²")
            print(f"  Average depth: {summary['average_depth']:.2f} m")
        
        # Step 4: 3D Visualization
        print("\n4. 3D Visualization")
        print("-" * 40)
        
        visualizer = Visualizer3D("output/visualizations")
        print("✓ 3D visualizer initialized")
        
        # Create 3D scene
        print("Creating 3D visualization...")
        plotter = visualizer.create_mining_scene(
            dem_path,
            mining_areas,
            satellite_image,
            "output/3d_visualization.png"
        )
        
        if plotter:
            print("✓ 3D visualization created")
            print("  Output: output/3d_visualization.png")
        else:
            print("⚠ Failed to create 3D visualization")
        
        # Step 5: Summary
        print("\n5. Analysis Summary")
        print("-" * 40)
        print("✓ Mining detection completed")
        print("✓ Volume calculation completed")
        print("✓ 3D visualization created")
        print("\nOutput files:")
        print("  - output/mining_areas.geojson")
        print("  - output/volumes.geojson")
        print("  - output/3d_visualization.png")
        
    except Exception as e:
        print(f"Error: {e}")
        return


if __name__ == "__main__":
    main()

