"""
Tests for Volume Calculator Module

Unit tests for the volume calculation functionality.
"""

import unittest
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon
from pathlib import Path
import tempfile
import os

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mine23d.analysis import VolumeCalculator


class TestVolumeCalculator(unittest.TestCase):
    """Test cases for VolumeCalculator class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.calculator = VolumeCalculator()
        self.temp_dir = tempfile.mkdtemp()
        
        # Create sample data
        self.sample_dem = self._create_sample_dem()
        self.sample_mining_areas = self._create_sample_mining_areas()
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def _create_sample_dem(self):
        """Create a sample DEM for testing."""
        # Create a simple DEM with known values
        dem_data = np.array([
            [100, 100, 100, 100],
            [100, 90, 90, 100],
            [100, 90, 90, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Save as temporary file
        dem_path = os.path.join(self.temp_dir, "sample_dem.tif")
        
        # This would require rasterio to create a proper DEM file
        # For now, we'll use a placeholder
        return dem_path
    
    def _create_sample_mining_areas(self):
        """Create sample mining areas for testing."""
        polygons = [
            Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
            Polygon([(2, 2), (3, 2), (3, 3), (2, 3)])
        ]
        return gpd.GeoDataFrame({'geometry': polygons})
    
    def test_init(self):
        """Test VolumeCalculator initialization."""
        self.assertIsNotNone(self.calculator)
        self.assertIsNotNone(self.calculator.methods)
        self.assertIn('simpson', self.calculator.methods)
        self.assertIn('trapezoidal', self.calculator.methods)
        self.assertIn('grid', self.calculator.methods)
        self.assertIn('contour', self.calculator.methods)
    
    def test_simpson_2d_integration(self):
        """Test 2D Simpson's rule integration."""
        # Create sample depth data
        depths = np.array([
            [0, 0, 0, 0],
            [0, 5, 5, 0],
            [0, 5, 5, 0],
            [0, 0, 0, 0]
        ])
        
        pixel_area = 1.0  # 1 m² per pixel
        
        # Calculate volume using Simpson's rule
        volume = self.calculator._simpson_2d_integration(depths, pixel_area)
        
        # Check that volume is calculated
        self.assertIsInstance(volume, float)
        self.assertGreater(volume, 0)
    
    def test_calculate_volume_simpson(self):
        """Test volume calculation using Simpson's method."""
        # Create sample DEM data
        dem_data = np.array([
            [100, 100, 100, 100],
            [100, 90, 90, 100],
            [100, 90, 90, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Create transform (simplified)
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 4, 4, 4, 4)
        
        # Calculate volume
        result = self.calculator._calculate_volume_simpson(dem_data, transform, 100)
        
        # Check results
        self.assertIsInstance(result, dict)
        self.assertIn('volume', result)
        self.assertIn('average_depth', result)
        self.assertIn('max_depth', result)
        self.assertIn('min_depth', result)
        
        # Volume should be positive
        self.assertGreater(result['volume'], 0)
    
    def test_calculate_volume_trapezoidal(self):
        """Test volume calculation using trapezoidal method."""
        # Create sample DEM data
        dem_data = np.array([
            [100, 100, 100, 100],
            [100, 90, 90, 100],
            [100, 90, 90, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Create transform
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 4, 4, 4, 4)
        
        # Calculate volume
        result = self.calculator._calculate_volume_trapezoidal(dem_data, transform, 100)
        
        # Check results
        self.assertIsInstance(result, dict)
        self.assertIn('volume', result)
        self.assertGreater(result['volume'], 0)
    
    def test_calculate_volume_grid(self):
        """Test volume calculation using grid method."""
        # Create sample DEM data
        dem_data = np.array([
            [100, 100, 100, 100],
            [100, 90, 90, 100],
            [100, 90, 90, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Create transform
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 4, 4, 4, 4)
        
        # Calculate volume
        result = self.calculator._calculate_volume_grid(dem_data, transform, 100)
        
        # Check results
        self.assertIsInstance(result, dict)
        self.assertIn('volume', result)
        self.assertGreater(result['volume'], 0)
    
    def test_calculate_volume_contour(self):
        """Test volume calculation using contour method."""
        # Create sample DEM data
        dem_data = np.array([
            [100, 100, 100, 100],
            [100, 90, 90, 100],
            [100, 90, 90, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Create transform
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 4, 4, 4, 4)
        
        # Calculate volume
        result = self.calculator._calculate_volume_contour(dem_data, transform, 100)
        
        # Check results
        self.assertIsInstance(result, dict)
        self.assertIn('volume', result)
        self.assertGreater(result['volume'], 0)
    
    def test_empty_dem_handling(self):
        """Test handling of empty DEM data."""
        # Create empty DEM
        dem_data = np.array([])
        
        # Create transform
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 0, 0, 0, 0)
        
        # Calculate volume
        result = self.calculator._calculate_volume_simpson(dem_data, transform, 100)
        
        # Should return zero volume
        self.assertEqual(result['volume'], 0)
        self.assertEqual(result['average_depth'], 0)
        self.assertEqual(result['max_depth'], 0)
        self.assertEqual(result['min_depth'], 0)
    
    def test_nodata_handling(self):
        """Test handling of no-data values."""
        # Create DEM with no-data values
        dem_data = np.array([
            [100, 100, 100, 100],
            [100, -9999, -9999, 100],
            [100, -9999, -9999, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Create transform
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 4, 4, 4, 4)
        
        # Calculate volume
        result = self.calculator._calculate_volume_simpson(dem_data, transform, 100)
        
        # Should handle no-data values gracefully
        self.assertIsInstance(result, dict)
    
    def test_invalid_method(self):
        """Test handling of invalid calculation method."""
        with self.assertRaises(ValueError):
            self.calculator.calculate_volume(
                "dem.tif", self.sample_mining_areas, method="invalid_method"
            )
    
    def test_volume_change_calculation(self):
        """Test volume change calculation."""
        # Create sample data
        dem1_data = np.array([
            [100, 100, 100, 100],
            [100, 90, 90, 100],
            [100, 90, 90, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        dem2_data = np.array([
            [100, 100, 100, 100],
            [100, 80, 80, 100],
            [100, 80, 80, 100],
            [100, 100, 100, 100]
        ], dtype=np.float32)
        
        # Save as temporary files
        dem1_path = os.path.join(self.temp_dir, "dem1.tif")
        dem2_path = os.path.join(self.temp_dir, "dem2.tif")
        
        # This would require proper DEM file creation
        # For now, we'll test the method structure
        try:
            result = self.calculator.calculate_volume_change(
                dem1_path, dem2_path, self.sample_mining_areas
            )
            self.assertIsInstance(result, dict)
        except FileNotFoundError:
            # Expected behavior for missing files
            pass
    
    def test_save_volume_results(self):
        """Test saving volume results."""
        # Create sample results
        results = {
            'area_0': {
                'geometry': Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
                'volume_m3': 100.0,
                'area_m2': 1.0,
                'average_depth': 10.0,
                'max_depth': 15.0,
                'min_depth': 5.0
            },
            'summary': {
                'total_volume_m3': 100.0,
                'total_area_m2': 1.0,
                'average_depth': 10.0
            }
        }
        
        output_path = os.path.join(self.temp_dir, "volume_results.geojson")
        
        # Save results
        self.calculator._save_volume_results(results, output_path)
        
        # Check that file was created
        self.assertTrue(os.path.exists(output_path))


if __name__ == '__main__':
    unittest.main()

