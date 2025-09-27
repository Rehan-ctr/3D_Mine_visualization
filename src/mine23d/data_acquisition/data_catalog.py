"""
Data Catalog Module

Manages data cataloging and indexing for satellite imagery,
DEM data, and boundary layers.
"""

import logging
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
import json
from datetime import datetime
import sqlite3

logger = logging.getLogger(__name__)


class DataCatalog:
    """
    Manages data cataloging and indexing.
    """
    
    def __init__(self, catalog_file: str = "data/catalog.db"):
        """
        Initialize the data catalog.
        
        Args:
            catalog_file: Path to catalog database file
        """
        self.catalog_file = Path(catalog_file)
        self.catalog_file.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
        
    def _init_database(self):
        """Initialize the catalog database."""
        try:
            with sqlite3.connect(self.catalog_file) as conn:
                cursor = conn.cursor()
                
                # Create tables
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS satellite_data (
                        id TEXT PRIMARY KEY,
                        file_path TEXT NOT NULL,
                        data_type TEXT NOT NULL,
                        sensor TEXT,
                        acquisition_date TEXT,
                        resolution REAL,
                        crs TEXT,
                        bounds TEXT,
                        added_date TEXT
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS dem_data (
                        id TEXT PRIMARY KEY,
                        file_path TEXT NOT NULL,
                        dem_type TEXT NOT NULL,
                        acquisition_date TEXT,
                        resolution REAL,
                        vertical_accuracy REAL,
                        crs TEXT,
                        bounds TEXT,
                        added_date TEXT
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS boundary_data (
                        id TEXT PRIMARY KEY,
                        file_path TEXT NOT NULL,
                        boundary_type TEXT NOT NULL,
                        level TEXT,
                        crs TEXT,
                        bounds TEXT,
                        added_date TEXT
                    )
                ''')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
    
    def add_satellite_data(self, 
                          file_path: str,
                          data_type: str,
                          sensor: str = None,
                          acquisition_date: str = None,
                          resolution: float = None,
                          crs: str = "EPSG:4326",
                          bounds: List[float] = None) -> str:
        """
        Add satellite data to catalog.
        
        Args:
            file_path: Path to satellite data file
            data_type: Type of data (EO, SAR, etc.)
            sensor: Sensor name
            acquisition_date: Date of acquisition
            resolution: Spatial resolution in meters
            crs: Coordinate reference system
            bounds: Bounding box [minx, miny, maxx, maxy]
            
        Returns:
            Dataset ID
        """
        try:
            dataset_id = f"sat_{data_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            with sqlite3.connect(self.catalog_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO satellite_data 
                    (id, file_path, data_type, sensor, acquisition_date, 
                     resolution, crs, bounds, added_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (dataset_id, file_path, data_type, sensor, acquisition_date,
                      resolution, crs, json.dumps(bounds) if bounds else None,
                      datetime.now().isoformat()))
                conn.commit()
            
            logger.info(f"Added satellite data: {dataset_id}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"Error adding satellite data: {e}")
            return None
    
    def add_dem_data(self, 
                    file_path: str,
                    dem_type: str,
                    acquisition_date: str = None,
                    resolution: float = None,
                    vertical_accuracy: float = None,
                    crs: str = "EPSG:4326",
                    bounds: List[float] = None) -> str:
        """
        Add DEM data to catalog.
        
        Args:
            file_path: Path to DEM file
            dem_type: Type of DEM (SRTM, ASTER, LiDAR, etc.)
            acquisition_date: Date of acquisition
            resolution: Spatial resolution in meters
            vertical_accuracy: Vertical accuracy in meters
            crs: Coordinate reference system
            bounds: Bounding box [minx, miny, maxx, maxy]
            
        Returns:
            Dataset ID
        """
        try:
            dataset_id = f"dem_{dem_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            with sqlite3.connect(self.catalog_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO dem_data 
                    (id, file_path, dem_type, acquisition_date, resolution,
                     vertical_accuracy, crs, bounds, added_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (dataset_id, file_path, dem_type, acquisition_date, resolution,
                      vertical_accuracy, crs, json.dumps(bounds) if bounds else None,
                      datetime.now().isoformat()))
                conn.commit()
            
            logger.info(f"Added DEM data: {dataset_id}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"Error adding DEM data: {e}")
            return None
    
    def add_boundary_data(self, 
                         file_path: str,
                         boundary_type: str,
                         level: str = None,
                         crs: str = "EPSG:4326",
                         bounds: List[float] = None) -> str:
        """
        Add boundary data to catalog.
        
        Args:
            file_path: Path to boundary file
            boundary_type: Type of boundary (district, block, state, etc.)
            level: Administrative level
            crs: Coordinate reference system
            bounds: Bounding box [minx, miny, maxx, maxy]
            
        Returns:
            Dataset ID
        """
        try:
            dataset_id = f"boundary_{boundary_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            with sqlite3.connect(self.catalog_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO boundary_data 
                    (id, file_path, boundary_type, level, crs, bounds, added_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (dataset_id, file_path, boundary_type, level, crs,
                      json.dumps(bounds) if bounds else None,
                      datetime.now().isoformat()))
                conn.commit()
            
            logger.info(f"Added boundary data: {dataset_id}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"Error adding boundary data: {e}")
            return None
    
    def search_data(self, 
                   data_type: str = None,
                   bounds: List[float] = None,
                   date_range: Tuple[str, str] = None) -> List[Dict]:
        """
        Search for data in catalog.
        
        Args:
            data_type: Type of data to search for
            bounds: Bounding box [minx, miny, maxx, maxy]
            date_range: Date range (start_date, end_date)
            
        Returns:
            List of matching datasets
        """
        try:
            results = []
            
            with sqlite3.connect(self.catalog_file) as conn:
                cursor = conn.cursor()
                
                # Search satellite data
                if data_type is None or data_type == "satellite":
                    query = "SELECT * FROM satellite_data WHERE 1=1"
                    params = []
                    
                    if bounds:
                        # Add spatial filter (simplified)
                        query += " AND bounds IS NOT NULL"
                    
                    if date_range:
                        query += " AND acquisition_date BETWEEN ? AND ?"
                        params.extend(date_range)
                    
                    cursor.execute(query, params)
                    for row in cursor.fetchall():
                        results.append({
                            'id': row[0],
                            'file_path': row[1],
                            'data_type': row[2],
                            'sensor': row[3],
                            'acquisition_date': row[4],
                            'resolution': row[5],
                            'crs': row[6],
                            'bounds': json.loads(row[7]) if row[7] else None,
                            'added_date': row[8],
                            'table': 'satellite_data'
                        })
                
                # Search DEM data
                if data_type is None or data_type == "dem":
                    query = "SELECT * FROM dem_data WHERE 1=1"
                    params = []
                    
                    if bounds:
                        query += " AND bounds IS NOT NULL"
                    
                    if date_range:
                        query += " AND acquisition_date BETWEEN ? AND ?"
                        params.extend(date_range)
                    
                    cursor.execute(query, params)
                    for row in cursor.fetchall():
                        results.append({
                            'id': row[0],
                            'file_path': row[1],
                            'dem_type': row[2],
                            'acquisition_date': row[3],
                            'resolution': row[4],
                            'vertical_accuracy': row[5],
                            'crs': row[6],
                            'bounds': json.loads(row[7]) if row[7] else None,
                            'added_date': row[8],
                            'table': 'dem_data'
                        })
                
                # Search boundary data
                if data_type is None or data_type == "boundary":
                    query = "SELECT * FROM boundary_data WHERE 1=1"
                    params = []
                    
                    if bounds:
                        query += " AND bounds IS NOT NULL"
                    
                    cursor.execute(query, params)
                    for row in cursor.fetchall():
                        results.append({
                            'id': row[0],
                            'file_path': row[1],
                            'boundary_type': row[2],
                            'level': row[3],
                            'crs': row[4],
                            'bounds': json.loads(row[5]) if row[5] else None,
                            'added_date': row[6],
                            'table': 'boundary_data'
                        })
            
            logger.info(f"Found {len(results)} datasets")
            return results
            
        except Exception as e:
            logger.error(f"Error searching data: {e}")
            return []
    
    def get_data_summary(self) -> Dict[str, int]:
        """
        Get summary of data in catalog.
        
        Returns:
            Dictionary with counts by data type
        """
        try:
            summary = {}
            
            with sqlite3.connect(self.catalog_file) as conn:
                cursor = conn.cursor()
                
                # Count satellite data
                cursor.execute("SELECT COUNT(*) FROM satellite_data")
                summary['satellite'] = cursor.fetchone()[0]
                
                # Count DEM data
                cursor.execute("SELECT COUNT(*) FROM dem_data")
                summary['dem'] = cursor.fetchone()[0]
                
                # Count boundary data
                cursor.execute("SELECT COUNT(*) FROM boundary_data")
                summary['boundary'] = cursor.fetchone()[0]
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting data summary: {e}")
            return {}
