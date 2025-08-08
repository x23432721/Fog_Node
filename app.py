"""
FogBus-Inspired Health Monitoring Fog Node Backend
==================================================

Main Flask application file that serves as the Fog Node in an IoT + Fog + Cloud architecture.
This component receives data from IoT health sensors, processes it locally, and forwards
selected data to the cloud layer.

Based on concepts from: "FogBus: A Lightweight Framework for Edge and Fog Computing" (IEEE, 2020)

Author: Master's Project - IoT Health Monitoring System
"""

from flask import Flask, jsonify, request, g
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import os
import logging
import time
import psutil
from datetime import datetime

# Initialize Flask app
app = Flask(__name__)

# Configure CORS to allow frontend connections
CORS(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:3000", "http://localhost:8080"],
        "methods": ["GET", "POST", "PUT", "DELETE"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

# Database Configuration
# Using SQLite for lightweight fog node storage as per FogBus architecture principles
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(basedir, "fog_node.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'fog-node-health-monitoring-2024'

# Initialize database
from database import db, init_db
init_db(app)

# Configure logging for fog node operations
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fog_node.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import models and routes after db initialization to avoid circular imports
from models import SensorData, CloudForwardedData
from routes import api_bp

# Register API blueprint
app.register_blueprint(api_bp, url_prefix='/api')

# Performance monitoring middleware
@app.before_request
def before_request():
    """Start timing for performance monitoring."""
    g.start_time = time.time()
    g.start_cpu = psutil.cpu_percent()
    g.start_memory = psutil.virtual_memory().percent

@app.after_request
def after_request(response):
    """Print performance metrics after each request."""
    if hasattr(g, 'start_time'):
        # Calculate request duration
        duration = (time.time() - g.start_time) * 1000  # Convert to milliseconds
        
        # Get system metrics
        end_cpu = psutil.cpu_percent()
        end_memory = psutil.virtual_memory().percent
        cpu_delta = end_cpu - g.start_cpu
        
        # Get request info
        method = request.method
        endpoint = request.endpoint or request.path
        status_code = response.status_code
        content_length = response.content_length or 0
        
        # Print performance metrics to terminal
        print(f"\n{'='*80}")
        print(f"🚀 SERVER PERFORMANCE METRICS")
        print(f"{'='*80}")
        print(f"📡 Request: {method} {request.path}")
        print(f"📊 Status: {status_code}")
        print(f"⏱️  Latency: {duration:.2f}ms")
        print(f"💾 Response Size: {content_length} bytes")
        print(f"🖥️  CPU Usage Change: {cpu_delta:+.1f}%")
        print(f"🧠 Memory Usage: {end_memory:.1f}%")
        print(f"🕐 Timestamp: {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
        
        # Performance rating
        if duration < 50:
            rating = "⚡ EXCELLENT"
        elif duration < 100:
            rating = "✅ GOOD"
        elif duration < 500:
            rating = "⚠️  SLOW"
        else:
            rating = "🐌 VERY SLOW"
        
        print(f"⭐ Performance: {rating}")
        print(f"{'='*80}\n")
        
        # Log to file as well
        logger.info(f"PERF | {method} {request.path} | {status_code} | {duration:.2f}ms | CPU: {cpu_delta:+.1f}% | MEM: {end_memory:.1f}%")
    
    return response

# Health check endpoint for fog node monitoring
@app.route('/health')
def health_check():
    """
    System health check endpoint for fog node status monitoring.
    Returns basic system information and database connectivity status.
    """
    try:
        # Test database connection
        db.session.execute('SELECT 1')
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database connection failed: {str(e)}")
        db_status = "disconnected"
    
    return jsonify({
        "status": "healthy" if db_status == "connected" else "unhealthy",
        "timestamp": datetime.utcnow().isoformat(),
        "fog_node_id": "fog-node-01",
        "database_status": db_status,
        "service": "IoT Health Monitoring Fog Node"
    })

# Root endpoint with system information
@app.route('/')
def index():
    """
    Root endpoint providing information about the fog node service.
    """
    return jsonify({
        "service": "FogBus-Inspired Health Monitoring Fog Node",
        "version": "1.0.0",
        "description": "Edge processing node for IoT health sensor data",
        "architecture": "IoT → Fog → Cloud",
        "endpoints": {
            "health": "/health",
            "sensor_data_post": "/api/sensor-data",
            "sensor_data_latest": "/api/sensor-data/latest", 
            "system_status": "/api/status"
        },
        "fog_node_capabilities": [
            "Real-time sensor data ingestion",
            "Local data validation and preprocessing", 
            "Edge storage with SQLite",
            "Selective cloud data forwarding",
            "Low-latency response for IoT devices"
        ]
    })

# Error handlers for robust fog node operation
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors with proper JSON response."""
    return jsonify({
        "error": "Resource not found",
        "fog_node_id": "fog-node-01",
        "timestamp": datetime.utcnow().isoformat()
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors with proper JSON response."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({
        "error": "Internal server error",
        "fog_node_id": "fog-node-01", 
        "timestamp": datetime.utcnow().isoformat()
    }), 500

# Database initialization
def create_tables():
    """
    Initialize database tables for fog node operations.
    Creates tables for local sensor data storage and cloud forwarding logs.
    """
    with app.app_context():
        try:
            db.create_all()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {str(e)}")

if __name__ == '__main__':
    # Initialize database tables
    create_tables()
    
    # Log fog node startup
    logger.info("=== FogBus Health Monitoring Fog Node Starting ===")
    logger.info("Fog Node ID: fog-node-01")
    logger.info("Architecture: IoT → Fog → Cloud")
    logger.info("Capabilities: Data ingestion, Edge processing, Cloud forwarding")
    
    # Start Flask development server
    # In production, use WSGI server like Gunicorn
    app.run(
        host='0.0.0.0',  # Allow connections from any IP for IoT device access
        port=5000,       # Standard port for fog node API
        debug=True       # Enable debug mode for development
    )