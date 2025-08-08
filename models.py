"""
Database Models for FogBus-Inspired Health Monitoring System
============================================================

SQLAlchemy models for the fog node's local database storage.
Implements lightweight data structures optimized for edge computing environments.

Models:
- SensorData: Stores incoming IoT health sensor readings
- CloudForwardedData: Logs data forwarded to cloud layer for audit trails

Based on FogBus framework principles for efficient edge data management.
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

# Import db instance from database module
from database import db

class SensorData(db.Model):
    """
    Model for storing IoT health sensor data at the fog node level.
    
    This table represents the primary data store for incoming sensor readings
    from various IoT health monitoring devices. Data is validated and preprocessed
    at the fog layer before potential forwarding to cloud infrastructure.
    """
    
    __tablename__ = 'sensor_data'
    
    # Primary key for unique record identification
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # Device identification and metadata
    device_id = db.Column(db.String(50), nullable=False, index=True)
    device_type = db.Column(db.String(30), default='health_monitor')
    patient_id = db.Column(db.String(50), index=True)  # Optional patient identifier
    
    # Temporal data for time-series analysis
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    received_at = db.Column(db.DateTime, default=datetime.utcnow)  # Fog node receipt time
    
    # Health monitoring sensor readings
    temperature = db.Column(db.Float)  # Body temperature in Celsius
    heart_rate = db.Column(db.Integer)  # Heart rate in BPM
    blood_pressure_systolic = db.Column(db.Integer)  # Systolic BP in mmHg
    blood_pressure_diastolic = db.Column(db.Integer)  # Diastolic BP in mmHg
    oxygen_saturation = db.Column(db.Float)  # SpO2 percentage
    
    # Data quality and processing metadata
    data_quality_score = db.Column(db.Float, default=1.0)  # 0.0 to 1.0 quality rating
    is_anomaly = db.Column(db.Boolean, default=False)  # Anomaly detection flag
    processing_status = db.Column(db.String(20), default='processed')  # processed, pending, error
    
    # Fog node processing information
    fog_node_id = db.Column(db.String(30), default='fog-node-01')
    is_forwarded_to_cloud = db.Column(db.Boolean, default=False)
    
    # JSON field for additional sensor data or metadata
    additional_data = db.Column(db.Text)  # JSON string for extensible data
    
    def __init__(self, device_id, temperature=None, heart_rate=None, 
                 blood_pressure_systolic=None, blood_pressure_diastolic=None,
                 oxygen_saturation=None, timestamp=None, patient_id=None,
                 additional_data=None):
        """
        Initialize a new sensor data record.
        
        Args:
            device_id (str): Unique identifier for the IoT device
            temperature (float): Body temperature reading
            heart_rate (int): Heart rate reading
            blood_pressure_systolic (int): Systolic blood pressure
            blood_pressure_diastolic (int): Diastolic blood pressure  
            oxygen_saturation (float): Blood oxygen saturation
            timestamp (datetime): When the reading was taken
            patient_id (str): Optional patient identifier
            additional_data (dict): Additional sensor data as dictionary
        """
        self.device_id = device_id
        self.temperature = temperature
        self.heart_rate = heart_rate
        self.blood_pressure_systolic = blood_pressure_systolic
        self.blood_pressure_diastolic = blood_pressure_diastolic
        self.oxygen_saturation = oxygen_saturation
        self.timestamp = timestamp or datetime.utcnow()
        self.patient_id = patient_id
        self.received_at = datetime.utcnow()
        
        # Store additional data as JSON string
        if additional_data:
            self.additional_data = json.dumps(additional_data)
    
    def to_dict(self):
        """
        Convert sensor data record to dictionary for JSON serialization.
        
        Returns:
            dict: Sensor data as dictionary with all fields
        """
        additional_data = {}
        if self.additional_data:
            try:
                additional_data = json.loads(self.additional_data)
            except json.JSONDecodeError:
                additional_data = {}
        
        return {
            'id': self.id,
            'device_id': self.device_id,
            'device_type': self.device_type,
            'patient_id': self.patient_id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'received_at': self.received_at.isoformat() if self.received_at else None,
            'temperature': self.temperature,
            'heart_rate': self.heart_rate,
            'blood_pressure_systolic': self.blood_pressure_systolic,
            'blood_pressure_diastolic': self.blood_pressure_diastolic,
            'oxygen_saturation': self.oxygen_saturation,
            'data_quality_score': self.data_quality_score,
            'is_anomaly': self.is_anomaly,
            'processing_status': self.processing_status,
            'fog_node_id': self.fog_node_id,
            'is_forwarded_to_cloud': self.is_forwarded_to_cloud,
            'additional_data': additional_data
        }
    
    def __repr__(self):
        """String representation of sensor data record."""
        return f'<SensorData {self.device_id} at {self.timestamp}>'


class CloudForwardedData(db.Model):
    """
    Model for tracking data forwarded from fog node to cloud infrastructure.
    
    This audit table maintains records of which sensor data has been sent
    to the cloud layer, supporting the fog computing architecture's
    selective data forwarding strategy.
    """
    
    __tablename__ = 'cloud_forwarded_data'
    
    # Primary key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # Reference to original sensor data
    sensor_data_id = db.Column(db.Integer, db.ForeignKey('sensor_data.id'), nullable=False)
    
    # Cloud forwarding metadata
    cloud_endpoint = db.Column(db.String(200))  # Target cloud API endpoint
    forwarded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    fog_node_id = db.Column(db.String(30), default='fog-node-01')
    
    # Forwarding status and results
    forwarding_status = db.Column(db.String(20), default='success')  # success, failed, pending
    cloud_response_code = db.Column(db.Integer)  # HTTP response code from cloud
    error_message = db.Column(db.Text)  # Error details if forwarding failed
    
    # Data transmission metrics
    payload_size_bytes = db.Column(db.Integer)  # Size of forwarded data
    transmission_time_ms = db.Column(db.Integer)  # Time taken for transmission
    
    # Relationship to sensor data
    sensor_data = db.relationship('SensorData', backref=db.backref('cloud_forwards', lazy=True))
    
    def __init__(self, sensor_data_id, cloud_endpoint=None, forwarding_status='success',
                 cloud_response_code=None, payload_size_bytes=None):
        """
        Initialize a cloud forwarding record.
        
        Args:
            sensor_data_id (int): ID of the sensor data being forwarded
            cloud_endpoint (str): Target cloud API endpoint
            forwarding_status (str): Status of the forwarding operation
            cloud_response_code (int): HTTP response code from cloud
            payload_size_bytes (int): Size of the payload in bytes
        """
        self.sensor_data_id = sensor_data_id
        self.cloud_endpoint = cloud_endpoint or "https://cloud-api.example.com/sensor-data"
        self.forwarding_status = forwarding_status
        self.cloud_response_code = cloud_response_code
        self.payload_size_bytes = payload_size_bytes
        self.forwarded_at = datetime.utcnow()
    
    def to_dict(self):
        """
        Convert cloud forwarding record to dictionary.
        
        Returns:
            dict: Cloud forwarding data as dictionary
        """
        return {
            'id': self.id,
            'sensor_data_id': self.sensor_data_id,
            'cloud_endpoint': self.cloud_endpoint,
            'forwarded_at': self.forwarded_at.isoformat(),
            'fog_node_id': self.fog_node_id,
            'forwarding_status': self.forwarding_status,
            'cloud_response_code': self.cloud_response_code,
            'error_message': self.error_message,
            'payload_size_bytes': self.payload_size_bytes,
            'transmission_time_ms': self.transmission_time_ms
        }
    
    def __repr__(self):
        """String representation of cloud forwarding record."""
        return f'<CloudForwardedData {self.sensor_data_id} → {self.cloud_endpoint}>'


# Database utility functions for common operations
def get_latest_sensor_data(limit=10, device_id=None):
    """
    Retrieve the most recent sensor data records from the fog node database.
    
    Args:
        limit (int): Maximum number of records to return
        device_id (str): Optional filter by specific device ID
    
    Returns:
        list: List of SensorData objects ordered by timestamp (newest first)
    """
    query = SensorData.query
    
    if device_id:
        query = query.filter_by(device_id=device_id)
    
    return query.order_by(SensorData.timestamp.desc()).limit(limit).all()


def get_sensor_data_stats():
    """
    Calculate basic statistics about sensor data stored in the fog node.
    
    Returns:
        dict: Statistics including total records, devices, and recent activity
    """
    total_records = SensorData.query.count()
    total_devices = db.session.query(SensorData.device_id).distinct().count()
    total_forwarded = SensorData.query.filter_by(is_forwarded_to_cloud=True).count()
    
    # Get latest record timestamp
    latest_record = SensorData.query.order_by(SensorData.timestamp.desc()).first()
    latest_timestamp = latest_record.timestamp.isoformat() if latest_record else None
    
    return {
        'total_records': total_records,
        'total_devices': total_devices,
        'total_forwarded_to_cloud': total_forwarded,
        'latest_record_timestamp': latest_timestamp,
        'forwarding_rate': round(total_forwarded / total_records * 100, 2) if total_records > 0 else 0
    }