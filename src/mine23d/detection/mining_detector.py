"""
Mining Area Detection Module

Implements spatial contextual modeling and machine learning-based
algorithms for detecting open crust mining areas from satellite imagery.
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Union
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.mask import mask
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import cv2
from scipy import ndimage
import joblib

logger = logging.getLogger(__name__)


class MiningDataset(Dataset):
    """Dataset class for mining detection training."""
    
    def __init__(self, images, labels, transform=None):
        self.images = images
        self.labels = labels
        self.transform = transform
    
    def __len__(self):
        return len(self.images)
    
    def __getitem__(self, idx):
        image = self.images[idx]
        label = self.labels[idx]
        
        if self.transform:
            image = self.transform(image)
        
        return torch.FloatTensor(image), torch.LongTensor([label])


class MiningDetectionCNN(nn.Module):
    """CNN model for mining detection."""
    
    def __init__(self, input_channels=3, num_classes=2):
        super(MiningDetectionCNN, self).__init__()
        
        self.conv1 = nn.Conv2d(input_channels, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        
        self.pool = nn.MaxPool2d(2, 2)
        self.dropout = nn.Dropout(0.5)
        
        # Calculate the size after convolutions
        self.fc1 = nn.Linear(128 * 32 * 32, 512)
        self.fc2 = nn.Linear(512, num_classes)
        
    def forward(self, x):
        x = self.pool(torch.relu(self.conv1(x)))
        x = self.pool(torch.relu(self.conv2(x)))
        x = self.pool(torch.relu(self.conv3(x)))
        
        x = x.view(-1, 128 * 32 * 32)
        x = self.dropout(torch.relu(self.fc1(x)))
        x = self.fc2(x)
        
        return x


class MiningDetector:
    """
    Main class for mining area detection using multiple approaches.
    """
    
    def __init__(self, model_dir: str = "models"):
        """
        Initialize the mining detector.
        
        Args:
            model_dir: Directory to store trained models
        """
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        self.cnn_model = None
        self.rf_model = None
        self.feature_extractor = None
        
    def extract_features(self, image: np.ndarray) -> np.ndarray:
        """
        Extract spatial and spectral features from satellite imagery.
        
        Args:
            image: Input satellite image (H, W, C)
            
        Returns:
            Feature vector
        """
        features = []
        
        # Spectral features
        if image.shape[2] >= 3:
            # NDVI-like indices
            red = image[:, :, 0]
            green = image[:, :, 1]
            blue = image[:, :, 2]
            
            # Calculate various indices
            ndvi = (green - red) / (green + red + 1e-8)
            ndwi = (green - blue) / (green + blue + 1e-8)
            
            features.extend([
                np.mean(ndvi), np.std(ndvi),
                np.mean(ndwi), np.std(ndwi),
                np.mean(red), np.std(red),
                np.mean(green), np.std(green),
                np.mean(blue), np.std(blue)
            ])
        
        # Texture features using GLCM
        gray = cv2.cvtColor(image.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        glcm = self._calculate_glcm(gray)
        
        features.extend([
            glcm['contrast'],
            glcm['dissimilarity'],
            glcm['homogeneity'],
            glcm['energy'],
            glcm['correlation']
        ])
        
        # Spatial features
        features.extend([
            np.mean(gray),
            np.std(gray),
            np.var(gray),
            np.median(gray)
        ])
        
        return np.array(features)
    
    def _calculate_glcm(self, image: np.ndarray) -> Dict:
        """Calculate Gray-Level Co-occurrence Matrix features."""
        from skimage.feature import graycomatrix, graycoprops
        
        # Quantize image to reduce computation
        image_quantized = (image / 16).astype(np.uint8)
        
        # Calculate GLCM
        glcm = graycomatrix(image_quantized, distances=[1], angles=[0], 
                           levels=16, symmetric=True, normed=True)
        
        # Extract features
        features = {
            'contrast': graycoprops(glcm, 'contrast')[0, 0],
            'dissimilarity': graycoprops(glcm, 'dissimilarity')[0, 0],
            'homogeneity': graycoprops(glcm, 'homogeneity')[0, 0],
            'energy': graycoprops(glcm, 'energy')[0, 0],
            'correlation': graycoprops(glcm, 'correlation')[0, 0]
        }
        
        return features
    
    def train_random_forest(self, 
                           training_data: List[np.ndarray],
                           training_labels: List[int],
                           test_size: float = 0.2) -> Dict:
        """
        Train Random Forest classifier for mining detection.
        
        Args:
            training_data: List of training images
            training_labels: List of corresponding labels
            test_size: Fraction of data to use for testing
            
        Returns:
            Training metrics
        """
        try:
            # Extract features
            X = []
            y = []
            
            for image, label in zip(training_data, training_labels):
                features = self.extract_features(image)
                X.append(features)
                y.append(label)
            
            X = np.array(X)
            y = np.array(y)
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42
            )
            
            # Train Random Forest
            self.rf_model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42
            )
            self.rf_model.fit(X_train, y_train)
            
            # Evaluate
            y_pred = self.rf_model.predict(X_test)
            
            metrics = {
                'accuracy': self.rf_model.score(X_test, y_test),
                'classification_report': classification_report(y_test, y_pred),
                'confusion_matrix': confusion_matrix(y_test, y_pred).tolist()
            }
            
            # Save model
            model_path = self.model_dir / "random_forest_model.joblib"
            joblib.dump(self.rf_model, model_path)
            
            logger.info(f"Random Forest model trained and saved to: {model_path}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error training Random Forest: {e}")
            return {}
    
    def train_cnn(self, 
                  training_data: List[np.ndarray],
                  training_labels: List[int],
                  epochs: int = 50,
                  batch_size: int = 32,
                  learning_rate: float = 0.001) -> Dict:
        """
        Train CNN model for mining detection.
        
        Args:
            training_data: List of training images
            training_labels: List of corresponding labels
            epochs: Number of training epochs
            batch_size: Batch size for training
            learning_rate: Learning rate
            
        Returns:
            Training metrics
        """
        try:
            # Prepare data
            dataset = MiningDataset(training_data, training_labels)
            dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
            
            # Initialize model
            self.cnn_model = MiningDetectionCNN()
            criterion = nn.CrossEntropyLoss()
            optimizer = optim.Adam(self.cnn_model.parameters(), lr=learning_rate)
            
            # Training loop
            losses = []
            for epoch in range(epochs):
                epoch_loss = 0
                for batch_images, batch_labels in dataloader:
                    optimizer.zero_grad()
                    outputs = self.cnn_model(batch_images)
                    loss = criterion(outputs, batch_labels.squeeze())
                    loss.backward()
                    optimizer.step()
                    epoch_loss += loss.item()
                
                losses.append(epoch_loss / len(dataloader))
                if epoch % 10 == 0:
                    logger.info(f"Epoch {epoch}, Loss: {epoch_loss / len(dataloader):.4f}")
            
            # Save model
            model_path = self.model_dir / "cnn_model.pth"
            torch.save(self.cnn_model.state_dict(), model_path)
            
            logger.info(f"CNN model trained and saved to: {model_path}")
            return {'losses': losses}
            
        except Exception as e:
            logger.error(f"Error training CNN: {e}")
            return {}
    
    def detect_mining_areas(self, 
                           image_path: str,
                           method: str = "random_forest",
                           output_path: Optional[str] = None) -> gpd.GeoDataFrame:
        """
        Detect mining areas in satellite imagery.
        
        Args:
            image_path: Path to satellite image
            method: Detection method ("random_forest", "cnn", "threshold")
            output_path: Path to save detection results
            
        Returns:
            GeoDataFrame with detected mining areas
        """
        try:
            with rasterio.open(image_path) as src:
                # Read image
                image = src.read()
                image = np.transpose(image, (1, 2, 0))  # Convert to (H, W, C)
                
                # Apply detection method
                if method == "random_forest":
                    mining_mask = self._detect_with_random_forest(image)
                elif method == "cnn":
                    mining_mask = self._detect_with_cnn(image)
                elif method == "threshold":
                    mining_mask = self._detect_with_threshold(image)
                else:
                    raise ValueError(f"Unknown detection method: {method}")
                
                # Convert mask to polygons
                mining_polygons = self._mask_to_polygons(
                    mining_mask, src.transform, src.crs
                )
                
                # Create GeoDataFrame
                gdf = gpd.GeoDataFrame(
                    {'geometry': mining_polygons},
                    crs=src.crs
                )
                
                # Add area information
                gdf['area_m2'] = gdf.geometry.area
                gdf['area_ha'] = gdf['area_m2'] / 10000
                
                # Save results if output path provided
                if output_path:
                    gdf.to_file(output_path, driver='GeoJSON')
                    logger.info(f"Detection results saved to: {output_path}")
                
                return gdf
                
        except Exception as e:
            logger.error(f"Error detecting mining areas: {e}")
            return gpd.GeoDataFrame()
    
    def _detect_with_random_forest(self, image: np.ndarray) -> np.ndarray:
        """Detect mining areas using Random Forest."""
        if self.rf_model is None:
            raise ValueError("Random Forest model not trained")
        
        # Create sliding window
        window_size = 64
        step_size = 32
        
        h, w = image.shape[:2]
        mining_mask = np.zeros((h, w), dtype=bool)
        
        for y in range(0, h - window_size, step_size):
            for x in range(0, w - window_size, step_size):
                # Extract patch
                patch = image[y:y+window_size, x:x+window_size]
                
                # Extract features
                features = self.extract_features(patch)
                
                # Predict
                prediction = self.rf_model.predict([features])[0]
                
                if prediction == 1:  # Mining area
                    mining_mask[y:y+window_size, x:x+window_size] = True
        
        return mining_mask
    
    def _detect_with_cnn(self, image: np.ndarray) -> np.ndarray:
        """Detect mining areas using CNN."""
        if self.cnn_model is None:
            raise ValueError("CNN model not trained")
        
        # Create sliding window
        window_size = 128
        step_size = 64
        
        h, w = image.shape[:2]
        mining_mask = np.zeros((h, w), dtype=bool)
        
        for y in range(0, h - window_size, step_size):
            for x in range(0, w - window_size, step_size):
                # Extract patch
                patch = image[y:y+window_size, x:x+window_size]
                
                # Normalize and reshape
                patch = patch.astype(np.float32) / 255.0
                patch = np.transpose(patch, (2, 0, 1))  # Convert to (C, H, W)
                patch = torch.FloatTensor(patch).unsqueeze(0)
                
                # Predict
                with torch.no_grad():
                    output = self.cnn_model(patch)
                    prediction = torch.argmax(output, dim=1).item()
                
                if prediction == 1:  # Mining area
                    mining_mask[y:y+window_size, x:x+window_size] = True
        
        return mining_mask
    
    def _detect_with_threshold(self, image: np.ndarray) -> np.ndarray:
        """Detect mining areas using threshold-based method."""
        # Convert to grayscale
        gray = cv2.cvtColor(image.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        
        # Apply threshold
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        
        return binary.astype(bool)
    
    def _mask_to_polygons(self, 
                         mask: np.ndarray, 
                         transform: rasterio.transform.Affine,
                         crs: rasterio.crs.CRS) -> List[Polygon]:
        """Convert binary mask to polygons."""
        # Find contours
        contours, _ = cv2.findContours(
            mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        polygons = []
        for contour in contours:
            if len(contour) >= 3:  # Need at least 3 points for polygon
                # Convert contour to polygon
                coords = contour.reshape(-1, 2)
                
                # Transform coordinates
                xs, ys = rasterio.transform.xy(transform, coords[:, 1], coords[:, 0])
                
                # Create polygon
                polygon_coords = list(zip(xs, ys))
                if len(polygon_coords) >= 3:
                    polygon = Polygon(polygon_coords)
                    if polygon.is_valid and polygon.area > 100:  # Filter small areas
                        polygons.append(polygon)
        
        return polygons
    
    def load_model(self, model_path: str, model_type: str = "random_forest"):
        """
        Load pre-trained model.
        
        Args:
            model_path: Path to model file
            model_type: Type of model ("random_forest" or "cnn")
        """
        try:
            if model_type == "random_forest":
                self.rf_model = joblib.load(model_path)
            elif model_type == "cnn":
                self.cnn_model = MiningDetectionCNN()
                self.cnn_model.load_state_dict(torch.load(model_path))
                self.cnn_model.eval()
            else:
                raise ValueError(f"Unknown model type: {model_type}")
            
            logger.info(f"Model loaded from: {model_path}")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")

