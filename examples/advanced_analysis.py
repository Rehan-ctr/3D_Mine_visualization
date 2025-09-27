#!/usr/bin/env python3
"""
Advanced Analysis Example for Open Crust Mining Activity Detection Tool

This example demonstrates advanced features including:
- Multi-temporal analysis
- Volume change detection
- Cross-section analysis
- Animation creation
"""

import os
import sys
from pathlib import Path
import numpy as np
import geopandas as gpd

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mine23d import DataAcquisition, MiningDetector, VolumeCalculator, Visualizer3D


def main():
    """Advanced analysis example."""
    print("Open Crust Mining Activity Detection Tool - Advanced Analysis")
    print("=" * 60)
    
    # Example data paths
    satellite_image_2020 = "data/satellite/image_2020.tif"
    satellite_image_2023 = "data/satellite/image_2023.tif"
    dem_2020 = "data/dem/dem_2020.tif"
    dem_2023 = "data/dem/dem_2023.tif"
    boundary_layer = "data/boundaries/study_area.geojson"
    
    # Check if example data exists
    required_files = [satellite_image_2020, satellite_image_2023, dem_2020, dem_2023]
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print(f"Warning: Missing files: {missing_files}")
        print("Please provide valid data files")
        return
    
    try:
        # Step 1: Multi-temporal Mining Detection
        print("\n1. Multi-temporal Mining Detection")
        print("-" * 40)
        
        detector = MiningDetector()
        
        # Detect mining areas for 2020
        print("Detecting mining areas for 2020...")
        mining_areas_2020 = detector.detect_mining_areas(
            satellite_image_2020,
            method="random_forest",
            output_path="output/mining_areas_2020.geojson"
        )
        
        # Detect mining areas for 2023
        print("Detecting mining areas for 2023...")
        mining_areas_2023 = detector.detect_mining_areas(
            satellite_image_2023,
            method="random_forest",
            output_path="output/mining_areas_2023.geojson"
        )
        
        print(f"✓ 2020: {len(mining_areas_2020)} mining areas")
        print(f"✓ 2023: {len(mining_areas_2023)} mining areas")
        
        # Step 2: Volume Change Analysis
        print("\n2. Volume Change Analysis")
        print("-" * 40)
        
        calculator = VolumeCalculator()
        
        # Calculate volumes for 2020
        print("Calculating volumes for 2020...")
        volumes_2020 = calculator.calculate_volume(
            dem_2020, mining_areas_2020, method="simpson"
        )
        
        # Calculate volumes for 2023
        print("Calculating volumes for 2023...")
        volumes_2023 = calculator.calculate_volume(
            dem_2023, mining_areas_2023, method="simpson"
        )
        
        # Calculate volume change
        print("Calculating volume change...")
        volume_change = calculator.calculate_volume_change(
            dem_2020, dem_2023, mining_areas_2023,
            output_path="output/volume_change.geojson"
        )
        
        if volume_change and 'summary' in volume_change:
            summary = volume_change['summary']
            print(f"✓ Volume change: {summary['total_volume_change_m3']:.2f} m³")
            print(f"  Change percentage: {summary['total_volume_change_percent']:.2f}%")
        
        # Step 3: Cross-section Analysis
        print("\n3. Cross-section Analysis")
        print("-" * 40)
        
        visualizer = Visualizer3D("output/visualizations")
        
        # Create cross-sections for each mining area
        for idx, row in mining_areas_2023.iterrows():
            # Get bounding box
            bounds = row.geometry.bounds
            start_point = (bounds[0], bounds[1])
            end_point = (bounds[2], bounds[3])
            
            # Create cross-section
            cross_section = visualizer.create_cross_section(
                dem_2023, mining_areas_2023.iloc[[idx]],
                start_point, end_point,
                f"output/cross_section_{idx}.json"
            )
            
            if cross_section:
                print(f"✓ Cross-section {idx} created")
        
        # Step 4: 3D Visualization with Animation
        print("\n4. 3D Visualization and Animation")
        print("-" * 40)
        
        # Create 3D scene for 2020
        print("Creating 3D visualization for 2020...")
        plotter_2020 = visualizer.create_mining_scene(
            dem_2020, mining_areas_2020,
            satellite_image_2020,
            "output/3d_visualization_2020.png"
        )
        
        # Create 3D scene for 2023
        print("Creating 3D visualization for 2023...")
        plotter_2023 = visualizer.create_mining_scene(
            dem_2023, mining_areas_2023,
            satellite_image_2023,
            "output/3d_visualization_2023.png"
        )
        
        # Create animation
        print("Creating animation...")
        visualizer.create_animation(
            dem_2023, mining_areas_2023,
            "output/mining_animation.gif",
            frames=60, duration=5.0
        )
        
        print("✓ 3D visualizations and animation created")
        
        # Step 5: Export 3D Models
        print("\n5. Export 3D Models")
        print("-" * 40)
        
        if plotter_2023:
            # Export to GLTF
            visualizer.export_to_gltf(plotter_2023, "output/mining_scene.gltf")
            print("✓ GLTF model exported")
            
            # Export to OBJ
            visualizer.export_to_obj(plotter_2023, "output/mining_scene.obj")
            print("✓ OBJ model exported")
        
        # Step 6: Summary Report
        print("\n6. Analysis Summary")
        print("-" * 40)
        print("✓ Multi-temporal detection completed")
        print("✓ Volume change analysis completed")
        print("✓ Cross-section analysis completed")
        print("✓ 3D visualizations created")
        print("✓ Animation created")
        print("✓ 3D models exported")
        
        print("\nOutput files:")
        print("  - output/mining_areas_2020.geojson")
        print("  - output/mining_areas_2023.geojson")
        print("  - output/volume_change.geojson")
        print("  - output/cross_section_*.json")
        print("  - output/3d_visualization_2020.png")
        print("  - output/3d_visualization_2023.png")
        print("  - output/mining_animation.gif")
        print("  - output/mining_scene.gltf")
        print("  - output/mining_scene.obj")
        
    except Exception as e:
        print(f"Error: {e}")
        return


if __name__ == "__main__":
    main()

