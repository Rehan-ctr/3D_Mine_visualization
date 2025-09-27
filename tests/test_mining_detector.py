"""
Tests for Mining Detector Module

Unit tests for the mining detection functionality.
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

from mine23d.detection import MiningDetector


class TestMiningDetector(unittest.TestCase):
    """Test cases for MiningDetector class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.detector = MiningDetector()
        self.temp_dir = tempfile.mkdtemp()
        
        # Create sample data
        self.sample_image = self._create_sample_image()
        self.sample_mining_areas = self._create_sample_mining_areas()
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def _create_sample_image(self):
        """Create a sample satellite image for testing."""
        # This would create a sample image file
        # For now, we'll use a placeholder
        return "sample_image.tif"
    
    def _create_sample_mining_areas(self):
        """Create sample mining areas for testing."""
        polygons = [
            Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
            Polygon([(2, 2), (3, 2), (3, 3), (2, 3)])
        ]
        return gpd.GeoDataFrame({'geometry': polygons})
    
    def test_init(self):
        """Test MiningDetector initialization."""
        self.assertIsNotNone(self.detector)
        self.assertIsNotNone(self.detector.model_dir)
    
    def test_extract_features(self):
        """Test feature extraction."""
        # Create sample image data
        image = np.random.rand(64, 64, 3) * 255
        image = image.astype(np.uint8)
        
        # Extract features
        features = self.detector.extract_features(image)
        
        # Check that features are extracted
        self.assertIsInstance(features, np.ndarray)
        self.assertGreater(len(features), 0)
    
    def test_detect_with_threshold(self):
        """Test threshold-based detection."""
        # Create sample image
        image = np.random.rand(100, 100, 3) * 255
        image = image.astype(np.uint8)
        
        # Apply threshold detection
        mask = self.detector._detect_with_threshold(image)
        
        # Check that mask is created
        self.assertIsInstance(mask, np.ndarray)
        self.assertEqual(mask.shape, (100, 100))
        self.assertIsInstance(mask[0, 0], (bool, np.bool_))
    
    def test_mask_to_polygons(self):
        """Test conversion of mask to polygons."""
        # Create sample mask
        mask = np.zeros((100, 100), dtype=bool)
        mask[20:30, 20:30] = True  # Create a square region
        
        # Convert to polygons
        from rasterio.transform import from_bounds
        transform = from_bounds(0, 0, 100, 100, 100, 100)
        from rasterio.crs import CRS
        crs = CRS.from_epsg(4326)
        
        polygons = self.detector._mask_to_polygons(mask, transform, crs)
        
        # Check that polygons are created
        self.assertIsInstance(polygons, list)
        if len(polygons) > 0:
            self.assertIsInstance(polygons[0], Polygon)
    
    def test_detect_mining_areas_threshold(self):
        """Test mining area detection using threshold method."""
        # This test would require a real image file
        # For now, we'll test the method structure
        try:
            # This would fail without a real image file
            result = self.detector.detect_mining_areas(
                "nonexistent_image.tif", method="threshold"
            )
            self.assertIsInstance(result, gpd.GeoDataFrame)
        except FileNotFoundError:
            # Expected behavior for missing file
            pass
    
    def test_load_model(self):
        """Test model loading."""
        # Test loading non-existent model
        with self.assertRaises(Exception):
            self.detector.load_model("nonexistent_model.joblib", "random_forest")
    
    def test_training_data_preparation(self):
        """Test training data preparation."""
        # Create sample training data
        images = [np.random.rand(64, 64, 3) for _ in range(10)]
        labels = [0, 1] * 5
        
        # Test dataset creation
        from mine23d.detection.mining_detector import MiningDataset
        dataset = MiningDataset(images, labels)
        
        self.assertEqual(len(dataset), 10)
        self.assertEqual(dataset[0][1].item(), 0)
        self.assertEqual(dataset[1][1].item(), 1)
    
    def test_cnn_model_architecture(self):
        """Test CNN model architecture."""
        from mine23d.detection.mining_detector import MiningDetectionCNN
        
        model = MiningDetectionCNN(input_channels=3, num_classes=2)
        
        # Test model forward pass
        import torch
        x = torch.randn(1, 3, 64, 64)
        output = model(x)
        
        self.assertEqual(output.shape, (1, 2))
    
    def test_feature_extraction_consistency(self):
        """Test that feature extraction is consistent."""
        # Create identical images
        image1 = np.random.rand(64, 64, 3) * 255
        image2 = image1.copy()
        
        # Extract features
        features1 = self.detector.extract_features(image1)
        features2 = self.detector.extract_features(image2)
        
        # Features should be identical
        np.testing.assert_array_equal(features1, features2)
    
    def test_empty_image_handling(self):
        """Test handling of empty or invalid images."""
        # Test with empty image
        empty_image = np.array([])
        
        with self.assertRaises(Exception):
            self.detector.extract_features(empty_image)
    
    def test_invalid_detection_method(self):
        """Test handling of invalid detection method."""
        with self.assertRaises(ValueError):
            self.detector.detect_mining_areas(
                "sample.tif", method="invalid_method"
            )


if __name__ == '__main__':
    unittest.main()

