"""
Web Application Module

Main Flask/FastAPI web application for the mining detection tool.
Provides REST API endpoints and web interface.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
import json
from datetime import datetime

# Web framework imports
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile, File, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

# Project imports
from ..data_acquisition import DataAcquisition
from ..detection import MiningDetector
from ..analysis import VolumeCalculator
from ..visualization import Visualizer3D

logger = logging.getLogger(__name__)


class WebApp:
    """
    Main web application class.
    """
    
    def __init__(self, 
                 app_type: str = "flask",
                 host: str = "0.0.0.0",
                 port: int = 8000,
                 debug: bool = False):
        """
        Initialize the web application.
        
        Args:
            app_type: Web framework type ("flask" or "fastapi")
            host: Host address
            port: Port number
            debug: Debug mode
        """
        self.app_type = app_type
        self.host = host
        self.port = port
        self.debug = debug
        
        # Initialize components
        self.data_acquisition = DataAcquisition()
        self.mining_detector = MiningDetector()
        self.volume_calculator = VolumeCalculator()
        self.visualizer_3d = Visualizer3D()
        
        # Create app
        if app_type == "flask":
            self.app = self._create_flask_app()
        elif app_type == "fastapi":
            self.app = self._create_fastapi_app()
        else:
            raise ValueError(f"Unknown app type: {app_type}")
    
    def _create_flask_app(self) -> Flask:
        """Create Flask application."""
        import os
        template_dir = os.path.join(os.getcwd(), 'templates')
        static_dir = os.path.join(os.getcwd(), 'static')
        app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
        CORS(app)
        
        # API routes
        @app.route('/api/health', methods=['GET'])
        def health_check():
            return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})
        
        @app.route('/api/detect', methods=['POST'])
        def detect_mining():
            try:
                data = request.get_json()
                image_path = data.get('image_path')
                method = data.get('method', 'random_forest')
                
                if not image_path:
                    return jsonify({'error': 'image_path is required'}), 400
                
                # Detect mining areas
                mining_areas = self.mining_detector.detect_mining_areas(image_path, method)
                
                # Convert to GeoJSON
                result = {
                    'mining_areas': json.loads(mining_areas.to_json()),
                    'total_areas': len(mining_areas),
                    'total_area_m2': mining_areas.geometry.area.sum() if not mining_areas.empty else 0
                }
                
                return jsonify(result)
                
            except Exception as e:
                logger.error(f"Error in detect_mining: {e}")
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/calculate_volume', methods=['POST'])
        def calculate_volume():
            try:
                data = request.get_json()
                dem_path = data.get('dem_path')
                mining_areas_geojson = data.get('mining_areas')
                method = data.get('method', 'simpson')
                
                if not dem_path or not mining_areas_geojson:
                    return jsonify({'error': 'dem_path and mining_areas are required'}), 400
                
                # Convert GeoJSON to GeoDataFrame
                import geopandas as gpd
                mining_areas = gpd.GeoDataFrame.from_features(mining_areas_geojson)
                
                # Calculate volumes
                volumes = self.volume_calculator.calculate_volume(dem_path, mining_areas, method)
                
                return jsonify(volumes)
                
            except Exception as e:
                logger.error(f"Error in calculate_volume: {e}")
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/visualize_3d', methods=['POST'])
        def visualize_3d():
            try:
                data = request.get_json()
                dem_path = data.get('dem_path')
                mining_areas_geojson = data.get('mining_areas')
                output_path = data.get('output_path', 'output/3d_visualization.png')
                
                if not dem_path or not mining_areas_geojson:
                    return jsonify({'error': 'dem_path and mining_areas are required'}), 400
                
                # Convert GeoJSON to GeoDataFrame
                import geopandas as gpd
                mining_areas = gpd.GeoDataFrame.from_features(mining_areas_geojson)
                
                # Create 3D visualization
                plotter = self.visualizer_3d.create_mining_scene(dem_path, mining_areas, output_path)
                
                if plotter is None:
                    return jsonify({'error': 'Failed to create 3D visualization'}), 500
                
                return jsonify({'output_path': output_path, 'status': 'success'})
                
            except Exception as e:
                logger.error(f"Error in visualize_3d: {e}")
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/upload', methods=['POST'])
        def upload_file():
            try:
                if 'file' not in request.files:
                    return jsonify({'error': 'No file provided'}), 400
                
                file = request.files['file']
                if file.filename == '':
                    return jsonify({'error': 'No file selected'}), 400
                
                # Save uploaded file
                upload_dir = Path('uploads')
                upload_dir.mkdir(exist_ok=True)
                
                file_path = upload_dir / file.filename
                file.save(file_path)
                
                return jsonify({'file_path': str(file_path), 'status': 'success'})
                
            except Exception as e:
                logger.error(f"Error in upload_file: {e}")
                return jsonify({'error': str(e)}), 500
        
        @app.route('/')
        def index():
            return render_template('index.html')
        
        @app.route('/map')
        def map_page():
            return render_template('map.html')
        
        return app
    
    def _create_fastapi_app(self) -> FastAPI:
        """Create FastAPI application."""
        app = FastAPI(title="Mining Detection API", version="1.0.0")
        
        # Mount static files
        app.mount("/static", StaticFiles(directory="static"), name="static")
        
        # Templates
        templates = Jinja2Templates(directory="templates")
        
        @app.get("/", response_class=HTMLResponse)
        async def index(request: Request):
            return templates.TemplateResponse("index.html", {"request": request})
        
        @app.get("/api/health")
        async def health_check():
            return {"status": "healthy", "timestamp": datetime.now().isoformat()}
        
        @app.post("/api/detect")
        async def detect_mining(data: Dict[str, Any]):
            try:
                image_path = data.get('image_path')
                method = data.get('method', 'random_forest')
                
                if not image_path:
                    raise HTTPException(status_code=400, detail="image_path is required")
                
                # Detect mining areas
                mining_areas = self.mining_detector.detect_mining_areas(image_path, method)
                
                # Convert to GeoJSON
                result = {
                    'mining_areas': json.loads(mining_areas.to_json()),
                    'total_areas': len(mining_areas),
                    'total_area_m2': mining_areas.geometry.area.sum() if not mining_areas.empty else 0
                }
                
                return result
                
            except Exception as e:
                logger.error(f"Error in detect_mining: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/api/calculate_volume")
        async def calculate_volume(data: Dict[str, Any]):
            try:
                dem_path = data.get('dem_path')
                mining_areas_geojson = data.get('mining_areas')
                method = data.get('method', 'simpson')
                
                if not dem_path or not mining_areas_geojson:
                    raise HTTPException(status_code=400, detail="dem_path and mining_areas are required")
                
                # Convert GeoJSON to GeoDataFrame
                import geopandas as gpd
                mining_areas = gpd.GeoDataFrame.from_features(mining_areas_geojson)
                
                # Calculate volumes
                volumes = self.volume_calculator.calculate_volume(dem_path, mining_areas, method)
                
                return volumes
                
            except Exception as e:
                logger.error(f"Error in calculate_volume: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/api/visualize_3d")
        async def visualize_3d(data: Dict[str, Any]):
            try:
                dem_path = data.get('dem_path')
                mining_areas_geojson = data.get('mining_areas')
                output_path = data.get('output_path', 'output/3d_visualization.png')
                
                if not dem_path or not mining_areas_geojson:
                    raise HTTPException(status_code=400, detail="dem_path and mining_areas are required")
                
                # Convert GeoJSON to GeoDataFrame
                import geopandas as gpd
                mining_areas = gpd.GeoDataFrame.from_features(mining_areas_geojson)
                
                # Create 3D visualization
                plotter = self.visualizer_3d.create_mining_scene(dem_path, mining_areas, output_path)
                
                if plotter is None:
                    raise HTTPException(status_code=500, detail="Failed to create 3D visualization")
                
                return {"output_path": output_path, "status": "success"}
                
            except Exception as e:
                logger.error(f"Error in visualize_3d: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/api/upload")
        async def upload_file(file: UploadFile = File(...)):
            try:
                # Save uploaded file
                upload_dir = Path('uploads')
                upload_dir.mkdir(exist_ok=True)
                
                file_path = upload_dir / file.filename
                with open(file_path, "wb") as buffer:
                    content = await file.read()
                    buffer.write(content)
                
                return {"file_path": str(file_path), "status": "success"}
                
            except Exception as e:
                logger.error(f"Error in upload_file: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        return app
    
    def run(self):
        """Run the web application."""
        try:
            if self.app_type == "flask":
                self.app.run(host=self.host, port=self.port, debug=self.debug)
            elif self.app_type == "fastapi":
                uvicorn.run(self.app, host=self.host, port=self.port)
            else:
                raise ValueError(f"Unknown app type: {self.app_type}")
                
        except Exception as e:
            logger.error(f"Error running web application: {e}")
            raise
    
    def get_app(self):
        """Get the application instance."""
        return self.app

