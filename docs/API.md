# API Documentation

## Open Crust Mining Activity Detection Tool API

This document describes the REST API endpoints for the Open Crust Mining Activity Detection Tool.

### Base URL
```
http://localhost:8000/api
```

### Authentication
Currently, no authentication is required. All endpoints are publicly accessible.

---

## Endpoints

### Health Check

#### GET /api/health
Check the health status of the API.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-26T10:30:00Z"
}
```

---

### Mining Detection

#### POST /api/detect
Detect mining areas in satellite imagery.

**Request Body:**
```json
{
  "image_path": "/path/to/satellite/image.tif",
  "method": "random_forest",
  "output_path": "/path/to/output.geojson"
}
```

**Parameters:**
- `image_path` (string, required): Path to satellite image file
- `method` (string, optional): Detection method (`random_forest`, `cnn`, `threshold`)
- `output_path` (string, optional): Path to save detection results

**Response:**
```json
{
  "mining_areas": {
    "type": "FeatureCollection",
    "features": [
      {
        "type": "Feature",
        "geometry": {
          "type": "Polygon",
          "coordinates": [[[x1, y1], [x2, y2], ...]]
        },
        "properties": {
          "area_m2": 1000.0,
          "area_ha": 0.1
        }
      }
    ]
  },
  "total_areas": 5,
  "total_area_m2": 5000.0
}
```

---

### Volume Calculation

#### POST /api/calculate_volume
Calculate mining volumes from DEM data and detected mining areas.

**Request Body:**
```json
{
  "dem_path": "/path/to/dem.tif",
  "mining_areas": {
    "type": "FeatureCollection",
    "features": [...]
  },
  "method": "simpson",
  "reference_elevation": 100.0,
  "output_path": "/path/to/volumes.geojson"
}
```

**Parameters:**
- `dem_path` (string, required): Path to DEM file
- `mining_areas` (object, required): GeoJSON of mining areas
- `method` (string, optional): Volume calculation method (`simpson`, `trapezoidal`, `grid`, `contour`)
- `reference_elevation` (number, optional): Reference elevation for volume calculation
- `output_path` (string, optional): Path to save volume results

**Response:**
```json
{
  "area_0": {
    "geometry": {...},
    "area_m2": 1000.0,
    "volume_m3": 5000.0,
    "average_depth": 5.0,
    "max_depth": 10.0,
    "min_depth": 2.0
  },
  "summary": {
    "total_volume_m3": 25000.0,
    "total_volume_hm3": 0.025,
    "total_area_m2": 5000.0,
    "total_area_ha": 0.5,
    "average_depth": 5.0
  }
}
```

---

### 3D Visualization

#### POST /api/visualize_3d
Create 3D visualization of mining areas.

**Request Body:**
```json
{
  "dem_path": "/path/to/dem.tif",
  "mining_areas": {
    "type": "FeatureCollection",
    "features": [...]
  },
  "satellite_image": "/path/to/satellite.tif",
  "output_path": "/path/to/3d_viz.png"
}
```

**Parameters:**
- `dem_path` (string, required): Path to DEM file
- `mining_areas` (object, required): GeoJSON of mining areas
- `satellite_image` (string, optional): Path to satellite image for texture
- `output_path` (string, optional): Path to save 3D visualization

**Response:**
```json
{
  "output_path": "/path/to/3d_viz.png",
  "status": "success"
}
```

---

### File Upload

#### POST /api/upload
Upload files to the server.

**Request:**
- Content-Type: `multipart/form-data`
- Field: `file` (file, required): File to upload

**Response:**
```json
{
  "file_path": "/uploads/filename.tif",
  "status": "success"
}
```

---

### Volume Change Analysis

#### POST /api/volume_change
Calculate volume change between two time periods.

**Request Body:**
```json
{
  "dem1_path": "/path/to/dem1.tif",
  "dem2_path": "/path/to/dem2.tif",
  "mining_areas": {
    "type": "FeatureCollection",
    "features": [...]
  },
  "output_path": "/path/to/change.geojson"
}
```

**Parameters:**
- `dem1_path` (string, required): Path to first DEM file
- `dem2_path` (string, required): Path to second DEM file
- `mining_areas` (object, required): GeoJSON of mining areas
- `output_path` (string, optional): Path to save change results

**Response:**
```json
{
  "area_0": {
    "volume_change_m3": 1000.0,
    "volume_change_percent": 20.0,
    "initial_volume": 5000.0,
    "final_volume": 6000.0
  },
  "summary": {
    "total_volume_change_m3": 5000.0,
    "total_volume_change_percent": 25.0,
    "initial_total_volume": 20000.0,
    "final_total_volume": 25000.0
  }
}
```

---

### Cross-Section Analysis

#### POST /api/cross_section
Create cross-section visualization.

**Request Body:**
```json
{
  "dem_path": "/path/to/dem.tif",
  "mining_areas": {
    "type": "FeatureCollection",
    "features": [...]
  },
  "start_point": [x1, y1],
  "end_point": [x2, y2],
  "output_path": "/path/to/cross_section.json"
}
```

**Parameters:**
- `dem_path` (string, required): Path to DEM file
- `mining_areas` (object, required): GeoJSON of mining areas
- `start_point` (array, required): Start point coordinates [x, y]
- `end_point` (array, required): End point coordinates [x, y]
- `output_path` (string, optional): Path to save cross-section data

**Response:**
```json
{
  "distances": [0, 10, 20, ...],
  "elevations": [100, 95, 90, ...],
  "start_point": [x1, y1],
  "end_point": [x2, y2]
}
```

---

### Animation Creation

#### POST /api/animation
Create animated 3D visualization.

**Request Body:**
```json
{
  "dem_path": "/path/to/dem.tif",
  "mining_areas": {
    "type": "FeatureCollection",
    "features": [...]
  },
  "output_path": "/path/to/animation.gif",
  "frames": 60,
  "duration": 5.0
}
```

**Parameters:**
- `dem_path` (string, required): Path to DEM file
- `mining_areas` (object, required): GeoJSON of mining areas
- `output_path` (string, optional): Path to save animation
- `frames` (integer, optional): Number of frames (default: 60)
- `duration` (number, optional): Animation duration in seconds (default: 5.0)

**Response:**
```json
{
  "output_path": "/path/to/animation.gif",
  "status": "success"
}
```

---

## Error Responses

All endpoints may return error responses in the following format:

```json
{
  "error": "Error message describing what went wrong",
  "status_code": 400
}
```

### Common Error Codes

- `400 Bad Request`: Invalid request parameters
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

---

## Example Usage

### Python Example

```python
import requests
import json

# Base URL
base_url = "http://localhost:8000/api"

# 1. Detect mining areas
detect_data = {
    "image_path": "/path/to/satellite.tif",
    "method": "random_forest"
}

response = requests.post(f"{base_url}/detect", json=detect_data)
mining_areas = response.json()

# 2. Calculate volumes
volume_data = {
    "dem_path": "/path/to/dem.tif",
    "mining_areas": mining_areas["mining_areas"],
    "method": "simpson"
}

response = requests.post(f"{base_url}/calculate_volume", json=volume_data)
volumes = response.json()

# 3. Create 3D visualization
viz_data = {
    "dem_path": "/path/to/dem.tif",
    "mining_areas": mining_areas["mining_areas"],
    "output_path": "/path/to/3d_viz.png"
}

response = requests.post(f"{base_url}/visualize_3d", json=viz_data)
visualization = response.json()
```

### cURL Example

```bash
# Detect mining areas
curl -X POST http://localhost:8000/api/detect \
  -H "Content-Type: application/json" \
  -d '{
    "image_path": "/path/to/satellite.tif",
    "method": "random_forest"
  }'

# Calculate volumes
curl -X POST http://localhost:8000/api/calculate_volume \
  -H "Content-Type: application/json" \
  -d '{
    "dem_path": "/path/to/dem.tif",
    "mining_areas": {...},
    "method": "simpson"
  }'
```

---

## Rate Limiting

The API has rate limiting enabled:
- **Limit**: 100 requests per hour per IP address
- **Headers**: Rate limit information is included in response headers

---

## File Formats

### Supported Input Formats

- **Satellite Images**: TIFF, GeoTIFF, IMG, HDF
- **DEM Files**: TIFF, GeoTIFF, IMG, HDF
- **Vector Data**: GeoJSON, Shapefile, KML

### Supported Output Formats

- **Vector Data**: GeoJSON, Shapefile
- **Raster Data**: TIFF, GeoTIFF, PNG, JPEG
- **3D Models**: GLTF, OBJ, PLY
- **Animations**: GIF, MP4

---

## Configuration

The API behavior can be configured using the `config/config.yaml` file. See the configuration documentation for details.

