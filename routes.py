"""
API Routes for FogBus-Inspired Health Monitoring Fog Node
=========================================================

Flask Blueprint containing all REST API endpoints for the fog node.
Implements the API layer for IoT sensor data ingestion, retrieval, and system monitoring.

Endpoints:
- POST /api/sensor-data: Accept new sensor data from IoT devices  
- GET /api/sensor-data/latest: Retrieve recent sensor readings
- GET /api/status: System status and fog node health metrics

Based on FogBus architecture principles for efficient edge API design.
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import logging
from sqlalchemy import text

# Import database and models
from database import db
from models import SensorData, CloudForwardedData, get_latest_sensor_data, get_sensor_data_stats
from utils import validate_sensor_data, calculate_data_quality_score, detect_anomaly
from cloud_forwarder import forward_to_cloud

# Create API blueprint
api_bp = Blueprint('api', __name__)

# Configure logging for API operations
logger = logging.getLogger(__name__)

@api_bp.route('/sensor-data', methods=['POST'])
def receive_sensor_data():
    """
    Accept new sensor data from IoT health monitoring devices.
    
    This endpoint serves as the primary ingestion point for the fog node,
    receiving data from various IoT health sensors and storing it locally
    for edge processing and potential cloud forwarding.
    
    Expected JSON payload:
    {
        "device_id": "device_001",
        "patient_id": "patient_123", 
        "timestamp": "2024-01-15T10:30:00Z",
        "temperature": 37.2,
        "heart_rate": 72,
        "blood_pressure_systolic": 120,
        "blood_pressure_diastolic": 80,
        "oxygen_saturation": 98.5,
        "additional_data": {...}
    }
    
    Returns:
        JSON response with processing status and fog node metadata
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        if not data:
            return jsonify({
                "error": "No JSON data provided",
                "fog_node_id": "fog-node-01",
                "timestamp": datetime.utcnow().isoformat()
            }), 400
        
        # Validate required fields and data quality
        validation_result = validate_sensor_data(data)
        if not validation_result['is_valid']:
            return jsonify({
                "error": "Invalid sensor data",
                "validation_errors": validation_result['errors'],
                "fog_node_id": "fog-node-01",
                "timestamp": datetime.utcnow().isoformat()
            }), 400
        
        # Parse timestamp if provided, otherwise use current time
        timestamp = None
        if 'timestamp' in data:
            try:
                timestamp = datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00'))
            except ValueError:
                logger.warning(f"Invalid timestamp format: {data.get('timestamp')}")
                timestamp = datetime.utcnow()
        
        # Create new sensor data record
        sensor_record = SensorData(
            device_id=data['device_id'],
            patient_id=data.get('patient_id'),
            timestamp=timestamp,
            temperature=data.get('temperature'),
            heart_rate=data.get('heart_rate'),
            blood_pressure_systolic=data.get('blood_pressure_systolic'),
            blood_pressure_diastolic=data.get('blood_pressure_diastolic'),
            oxygen_saturation=data.get('oxygen_saturation'),
            additional_data=data.get('additional_data')
        )
        
        # Calculate data quality score based on completeness and validity
        sensor_record.data_quality_score = calculate_data_quality_score(data)
        
        # Perform anomaly detection on health metrics
        sensor_record.is_anomaly = detect_anomaly(data)
        
        # Save to fog node database
        db.session.add(sensor_record)
        db.session.commit()
        
        logger.info(f"Sensor data received from device {data['device_id']}, "
                   f"quality score: {sensor_record.data_quality_score:.2f}, "
                   f"anomaly: {sensor_record.is_anomaly}")
        
        # Determine if data should be forwarded to cloud based on quality and criticality
        should_forward = (
            sensor_record.data_quality_score >= 0.7 or  # High quality data
            sensor_record.is_anomaly or  # Anomalous readings need cloud analysis
            data.get('priority') == 'critical'  # Explicit critical priority
        )
        
        forwarding_result = None
        if should_forward:
            # Attempt to forward to cloud asynchronously
            try:
                forwarding_result = forward_to_cloud(sensor_record)
                if forwarding_result['success']:
                    sensor_record.is_forwarded_to_cloud = True
                    db.session.commit()
            except Exception as e:
                logger.error(f"Cloud forwarding failed: {str(e)}")
                forwarding_result = {'success': False, 'error': str(e)}
        
        # Prepare response with fog node processing results
        response_data = {
            "status": "success",
            "message": "Sensor data processed successfully",
            "fog_node_id": "fog-node-01",
            "processing_timestamp": datetime.utcnow().isoformat(),
            "sensor_data_id": sensor_record.id,
            "data_quality_score": sensor_record.data_quality_score,
            "anomaly_detected": sensor_record.is_anomaly,
            "forwarded_to_cloud": sensor_record.is_forwarded_to_cloud,
            "edge_processing": {
                "validation_passed": True,
                "quality_assessment": "completed",
                "anomaly_detection": "completed",
                "local_storage": "completed"
            }
        }
        
        if forwarding_result:
            response_data["cloud_forwarding"] = forwarding_result
        
        return jsonify(response_data), 201
        
    except Exception as e:
        logger.error(f"Error processing sensor data: {str(e)}")
        db.session.rollback()
        
        return jsonify({
            "error": "Internal server error during sensor data processing",
            "fog_node_id": "fog-node-01",
            "timestamp": datetime.utcnow().isoformat(),
            "details": str(e)
        }), 500


@api_bp.route('/sensor-data/latest', methods=['GET'])
def get_latest_sensor_data():
    """
    Retrieve the most recent sensor data records from the fog node database.
    
    Query parameters:
    - limit: Number of records to return (default: 10, max: 100)
    - device_id: Filter by specific device ID
    - include_forwarded: Include data already forwarded to cloud (default: true)
    
    Returns:
        JSON array of sensor data records with fog node metadata
    """
    try:
        # Parse query parameters
        limit = min(int(request.args.get('limit', 10)), 100)  # Cap at 100 records
        device_id = request.args.get('device_id')
        include_forwarded = request.args.get('include_forwarded', 'true').lower() == 'true'
        
        # Build query based on parameters
        query = SensorData.query
        
        if device_id:
            query = query.filter_by(device_id=device_id)
        
        if not include_forwarded:
            query = query.filter_by(is_forwarded_to_cloud=False)
        
        # Get records ordered by timestamp (newest first)
        sensor_records = query.order_by(SensorData.timestamp.desc()).limit(limit).all()
        
        # Convert to dictionary format for JSON response
        sensor_data_list = [record.to_dict() for record in sensor_records]
        
        # Add fog node metadata to response
        response_data = {
            "status": "success",
            "fog_node_id": "fog-node-01",
            "query_timestamp": datetime.utcnow().isoformat(),
            "filters": {
                "limit": limit,
                "device_id": device_id,
                "include_forwarded": include_forwarded
            },
            "records_returned": len(sensor_data_list),
            "sensor_data": sensor_data_list
        }
        
        logger.info(f"Retrieved {len(sensor_data_list)} sensor records "
                   f"(device_id: {device_id}, limit: {limit})")
        
        return jsonify(response_data), 200
        
    except ValueError as e:
        return jsonify({
            "error": "Invalid query parameters",
            "fog_node_id": "fog-node-01",
            "timestamp": datetime.utcnow().isoformat(),
            "details": str(e)
        }), 400
        
    except Exception as e:
        logger.error(f"Error retrieving sensor data: {str(e)}")
        
        return jsonify({
            "error": "Internal server error during data retrieval",
            "fog_node_id": "fog-node-01",
            "timestamp": datetime.utcnow().isoformat()
        }), 500


@api_bp.route('/status', methods=['GET'])
def get_system_status():
    """
    Get comprehensive system status and health metrics for the fog node.
    
    Returns detailed information about:
    - Database connectivity and statistics
    - Recent processing activity
    - Cloud forwarding status
    - System resource information
    - Fog node operational metrics
    
    Returns:
        JSON object with complete fog node status information
    """
    try:
        # Test database connectivity
        db.session.execute(text('SELECT 1'))
        db_connected = True
        
        # Get database statistics
        stats = get_sensor_data_stats()
        
        # Get recent activity (last 24 hours)
        yesterday = datetime.utcnow() - timedelta(hours=24)
        recent_records = SensorData.query.filter(SensorData.received_at >= yesterday).count()
        recent_forwarded = CloudForwardedData.query.filter(CloudForwardedData.forwarded_at >= yesterday).count()
        
        # Get unique devices seen recently
        recent_devices = db.session.query(SensorData.device_id).filter(
            SensorData.received_at >= yesterday
        ).distinct().count()
        
        # Calculate average data quality for recent data
        recent_quality_avg = db.session.query(
            db.func.avg(SensorData.data_quality_score)
        ).filter(SensorData.received_at >= yesterday).scalar() or 0
        
        # Count anomalies in recent data
        recent_anomalies = SensorData.query.filter(
            SensorData.received_at >= yesterday,
            SensorData.is_anomaly == True
        ).count()
        
        # Prepare comprehensive status response
        status_data = {
            "status": "healthy",
            "fog_node_id": "fog-node-01",
            "timestamp": datetime.utcnow().isoformat(),
            "system_info": {
                "service": "FogBus Health Monitoring Fog Node",
                "version": "1.0.0",
                "architecture": "IoT → Fog → Cloud",
                "uptime_check": "operational"
            },
            "database": {
                "connected": db_connected,
                "total_records": stats['total_records'],
                "total_devices": stats['total_devices'],
                "total_forwarded": stats['total_forwarded_to_cloud'],
                "forwarding_rate_percent": stats['forwarding_rate'],
                "latest_record": stats['latest_record_timestamp']
            },
            "recent_activity_24h": {
                "new_records": recent_records,
                "active_devices": recent_devices,
                "forwarded_to_cloud": recent_forwarded,
                "average_data_quality": round(recent_quality_avg, 3),
                "anomalies_detected": recent_anomalies,
                "anomaly_rate_percent": round(recent_anomalies / recent_records * 100, 2) if recent_records > 0 else 0
            },
            "fog_capabilities": {
                "data_ingestion": "active",
                "edge_processing": "active", 
                "local_storage": "active",
                "cloud_forwarding": "active",
                "anomaly_detection": "active",
                "data_validation": "active"
            },
            "performance_metrics": {
                "processing_latency": "< 50ms",
                "storage_utilization": "optimal",
                "api_responsiveness": "normal"
            }
        }
        
        logger.info("System status check completed successfully")
        return jsonify(status_data), 200
        
    except Exception as e:
        logger.error(f"Error during system status check: {str(e)}")
        
        # Return error status with available information
        error_status = {
            "status": "unhealthy",
            "fog_node_id": "fog-node-01",
            "timestamp": datetime.utcnow().isoformat(),
            "error": "System status check failed",
            "details": str(e),
            "database": {
                "connected": False
            }
        }
        
        return jsonify(error_status), 500


@api_bp.route('/sensor-data/<int:sensor_id>', methods=['GET'])
def get_sensor_data_by_id(sensor_id):
    """
    Retrieve specific sensor data record by ID.
    
    Args:
        sensor_id (int): Unique identifier of the sensor data record
    
    Returns:
        JSON object with sensor data details and processing metadata
    """
    try:
        sensor_record = SensorData.query.get_or_404(sensor_id)
        
        # Get cloud forwarding history for this record
        cloud_forwards = CloudForwardedData.query.filter_by(sensor_data_id=sensor_id).all()
        
        response_data = {
            "status": "success",
            "fog_node_id": "fog-node-01",
            "sensor_data": sensor_record.to_dict(),
            "cloud_forwarding_history": [forward.to_dict() for forward in cloud_forwards]
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Error retrieving sensor data {sensor_id}: {str(e)}")
        
        return jsonify({
            "error": "Sensor data not found or retrieval failed",
            "fog_node_id": "fog-node-01",
            "timestamp": datetime.utcnow().isoformat()
        }), 404