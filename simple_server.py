#!/usr/bin/env python3
"""
Simple working web server for testing
"""

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import os
import json
from datetime import datetime

app = Flask(__name__, 
           template_folder=os.path.join(os.getcwd(), 'templates'),
           static_folder=os.path.join(os.getcwd(), 'static'))
CORS(app)

# Create upload directory
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/map')
def map_page():
    return render_template('map.html')

@app.route('/api/health')
def health():
    return jsonify({'status': 'healthy', 'message': 'Server is running!'})

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file uploads"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file:
            # Save file
            filename = file.filename
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            
            return jsonify({
                'status': 'success',
                'file_path': file_path,
                'filename': filename,
                'message': 'File uploaded successfully'
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analyze', methods=['POST'])
def analyze_data():
    """Handle analysis requests"""
    try:
        data = request.get_json()
        satellite_path = data.get('satellite_path')
        dem_path = data.get('dem_path')
        method = data.get('method', 'random_forest')
        
        # Simulate analysis processing
        # In a real implementation, this would run the actual mining detection algorithms
        
        # Mock analysis results
        analysis_results = {
            'status': 'success',
            'totalAreas': 8,
            'totalArea': 23.5,
            'totalVolume': 75000,
            'avgDepth': 6.2,
            'method_used': method,
            'mining_areas': {
                'type': 'FeatureCollection',
                'features': [
                    {
                        'type': 'Feature',
                        'geometry': {
                            'type': 'Polygon',
                            'coordinates': [[[0.1, 0.1], [0.12, 0.1], [0.12, 0.12], [0.1, 0.12], [0.1, 0.1]]]
                        },
                        'properties': {
                            'area_m2': 5000,
                            'depth': 5.8,
                            'volume': 29000,
                            'confidence': 0.85
                        }
                    },
                    {
                        'type': 'Feature',
                        'geometry': {
                            'type': 'Polygon',
                            'coordinates': [[[0.15, 0.15], [0.18, 0.15], [0.18, 0.18], [0.15, 0.18], [0.15, 0.15]]]
                        },
                        'properties': {
                            'area_m2': 8000,
                            'depth': 6.5,
                            'volume': 52000,
                            'confidence': 0.92
                        }
                    }
                ]
            },
            'processing_time': '2.3 seconds',
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify(analysis_results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Starting simple web server...")
    print("Open your browser to: http://127.0.0.1:8000")
    app.run(host='127.0.0.1', port=8000, debug=True)
