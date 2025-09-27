# Sample Data for Mining Detection Tool

This directory contains sample data files to test the mining detection tool.

## How to Use Real Data

### 1. Upload Satellite Imagery
- **Format**: GeoTIFF (.tif), JPEG (.jpg), PNG (.png)
- **Requirements**: Georeferenced satellite imagery
- **Recommended**: High-resolution multispectral or SAR imagery

### 2. Upload DEM Data (Optional)
- **Format**: GeoTIFF (.tif), SRTM (.hgt), ASTER DEM
- **Requirements**: Digital Elevation Model for volume calculations
- **Recommended**: High-resolution DEM data

### 3. Run Analysis
- Click "Start Analysis" after uploading files
- The tool will process your data and show real results
- Results will replace the demo data on the map and in statistics

## Demo vs Real Data

### Demo Mode (Current)
- Shows sample mining areas with fixed coordinates
- Displays mock statistics (15 areas, 45.2 ha, etc.)
- Uses hardcoded polygons for demonstration

### Real Analysis Mode
- Processes your uploaded satellite imagery
- Runs machine learning detection algorithms
- Calculates actual mining areas and volumes
- Shows real geographic coordinates and statistics

## Expected Results

When you upload real data, you should see:
- **Different mining areas** based on your imagery
- **Real coordinates** corresponding to your data location
- **Actual statistics** calculated from detected areas
- **Dynamic map** that fits to your data bounds

## Troubleshooting

If analysis fails:
1. Ensure your files are properly georeferenced
2. Check file formats are supported
3. Verify files are not corrupted
4. Check browser console for error messages

The tool will fall back to demo data if real analysis fails.

