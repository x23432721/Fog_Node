"""
Cloud Forwarding Module for FogBus-Inspired Health Monitoring System
====================================================================

Handles selective data forwarding from fog node to cloud infrastructure.
Implements intelligent filtering and batching strategies based on data quality,
criticality, and fog computing principles.

Based on FogBus framework concepts for efficient fog-to-cloud communication.
"""

import requests
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import time

# Import database components
from database import db
from models import CloudForwardedData

# Configure logging for cloud forwarding operations
logger = logging.getLogger(__name__)

# Cloud API configuration
CLOUD_API_CONFIG = {
    "base_url": "https://cloud-api.healthmonitor.example.com",
    "endpoints": {
        "sensor_data": "/api/v1/sensor-data",
        "batch_data": "/api/v1/sensor-data/batch", 
        "alerts": "/api/v1/alerts"
    },
    "timeout": 30,  # Request timeout in seconds
    "retry_attempts": 3,
    "api_key": "fog-node-01-api-key-placeholder"
}

def forward_to_cloud(sensor_data, priority: str = "normal") -> Dict[str, Any]:
    """
    Forward sensor data from fog node to cloud infrastructure.
    
    This function implements the core fog-to-cloud communication strategy,
    deciding when and how to transmit data based on quality, criticality,
    and network conditions.
    
    Args:
        sensor_data: SensorData model instance to forward
        priority: Priority level ("normal", "high", "critical")
    
    Returns:
        dict: Result of forwarding operation with status and metadata
    """
    start_time = time.time()
    
    try:
        # Prepare payload for cloud transmission
        cloud_payload = prepare_cloud_payload(sensor_data, priority)
        
        # Determine target endpoint based on data characteristics
        endpoint = select_cloud_endpoint(sensor_data, priority)
        full_url = f"{CLOUD_API_CONFIG['base_url']}{endpoint}"
        
        # Set up request headers with fog node identification
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": CLOUD_API_CONFIG["api_key"],
            "X-Fog-Node-ID": "fog-node-01",
            "X-Data-Priority": priority,
            "X-Forwarding-Timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Forwarding sensor data {sensor_data.id} to cloud "
                   f"(priority: {priority}, endpoint: {endpoint})")
        
        # In a real implementation, this would make an actual HTTP request
        # For this prototype, we'll simulate the cloud API response
        cloud_response = simulate_cloud_api_call(full_url, cloud_payload, headers)
        
        # Calculate transmission metrics
        transmission_time = int((time.time() - start_time) * 1000)  # Convert to milliseconds
        payload_size = len(json.dumps(cloud_payload).encode('utf-8'))
        
        # Create cloud forwarding record for audit trail
        forwarding_record = CloudForwardedData(
            sensor_data_id=sensor_data.id,
            cloud_endpoint=full_url,
            forwarding_status="success" if cloud_response["success"] else "failed",
            cloud_response_code=cloud_response.get("status_code", 200),
            payload_size_bytes=payload_size,
            transmission_time_ms=transmission_time
        )
        
        if not cloud_response["success"]:
            forwarding_record.error_message = cloud_response.get("error", "Unknown error")
        
        # Save forwarding record to fog node database
        db.session.add(forwarding_record)
        db.session.commit()
        
        # Prepare result summary
        result = {
            "success": cloud_response["success"],
            "cloud_endpoint": full_url,
            "transmission_time_ms": transmission_time,
            "payload_size_bytes": payload_size,
            "priority": priority,
            "fog_processing": {
                "data_quality_score": sensor_data.data_quality_score,
                "anomaly_detected": sensor_data.is_anomaly,
                "local_storage_id": sensor_data.id
            }
        }
        
        if cloud_response["success"]:
            result["cloud_response"] = {
                "status_code": cloud_response.get("status_code", 200),
                "cloud_data_id": cloud_response.get("cloud_data_id"),
                "processing_time": cloud_response.get("processing_time")
            }
            logger.info(f"Successfully forwarded sensor data {sensor_data.id} to cloud")
        else:
            result["error"] = cloud_response.get("error")
            logger.warning(f"Failed to forward sensor data {sensor_data.id}: {result['error']}")
        
        return result
        
    except Exception as e:
        logger.error(f"Exception during cloud forwarding: {str(e)}")
        
        # Record failed forwarding attempt
        try:
            failed_record = CloudForwardedData(
                sensor_data_id=sensor_data.id,
                cloud_endpoint=f"{CLOUD_API_CONFIG['base_url']}/error",
                forwarding_status="failed",
                error_message=str(e)
            )
            db.session.add(failed_record)
            db.session.commit()
        except:
            pass  # Don't let database errors prevent error response
        
        return {
            "success": False,
            "error": f"Cloud forwarding exception: {str(e)}",
            "fog_node_id": "fog-node-01"
        }


def prepare_cloud_payload(sensor_data, priority: str) -> Dict[str, Any]:
    """
    Prepare sensor data payload for cloud transmission.
    
    Formats the fog node's sensor data into the structure expected
    by the cloud API, including fog processing metadata.
    
    Args:
        sensor_data: SensorData model instance
        priority: Priority level for transmission
    
    Returns:
        dict: Formatted payload for cloud API
    """
    payload = {
        "fog_metadata": {
            "fog_node_id": "fog-node-01",
            "fog_processing_timestamp": datetime.utcnow().isoformat(),
            "data_quality_score": sensor_data.data_quality_score,
            "anomaly_detected": sensor_data.is_anomaly,
            "priority": priority,
            "local_storage_id": sensor_data.id
        },
        "device_info": {
            "device_id": sensor_data.device_id,
            "device_type": sensor_data.device_type,
            "patient_id": sensor_data.patient_id
        },
        "sensor_readings": {
            "timestamp": sensor_data.timestamp.isoformat(),
            "temperature": sensor_data.temperature,
            "heart_rate": sensor_data.heart_rate,
            "blood_pressure": {
                "systolic": sensor_data.blood_pressure_systolic,
                "diastolic": sensor_data.blood_pressure_diastolic
            } if sensor_data.blood_pressure_systolic and sensor_data.blood_pressure_diastolic else None,
            "oxygen_saturation": sensor_data.oxygen_saturation
        },
        "quality_metrics": {
            "data_completeness": calculate_data_completeness(sensor_data),
            "reading_validity": validate_health_readings(sensor_data),
            "fog_confidence_score": sensor_data.data_quality_score
        }
    }
    
    # Add additional data if present
    if sensor_data.additional_data:
        try:
            additional_data = json.loads(sensor_data.additional_data)
            payload["additional_sensor_data"] = additional_data
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse additional data for sensor {sensor_data.id}")
    
    return payload


def select_cloud_endpoint(sensor_data, priority: str) -> str:
    """
    Select appropriate cloud endpoint based on data characteristics.
    
    Implements intelligent routing based on fog computing principles:
    - Critical/anomalous data goes to real-time processing endpoints
    - Normal data goes to batch processing endpoints
    - Alerts trigger specialized alert endpoints
    
    Args:
        sensor_data: SensorData model instance
        priority: Priority level
    
    Returns:
        str: Selected cloud endpoint path
    """
    # Route critical or anomalous data to real-time endpoints
    if priority == "critical" or sensor_data.is_anomaly:
        return CLOUD_API_CONFIG["endpoints"]["alerts"]
    
    # Route high-quality individual readings to standard endpoint
    if sensor_data.data_quality_score >= 0.8:
        return CLOUD_API_CONFIG["endpoints"]["sensor_data"]
    
    # Route lower-quality data to batch processing
    return CLOUD_API_CONFIG["endpoints"]["batch_data"]


def simulate_cloud_api_call(url: str, payload: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
    """
    Simulate cloud API response for prototype purposes.
    
    In a real implementation, this would be replaced with actual HTTP requests
    to the cloud infrastructure. This simulation provides realistic response
    patterns for development and testing.
    
    Args:
        url: Target cloud API URL
        payload: Data payload to send
        headers: Request headers
    
    Returns:
        dict: Simulated cloud API response
    """
    # Simulate processing delay based on endpoint type
    if "/alerts" in url:
        processing_time = 50  # Critical alerts processed quickly
    elif "/batch" in url:
        processing_time = 200  # Batch processing takes longer
    else:
        processing_time = 100  # Standard processing time
    
    # Simulate occasional failures (5% failure rate)
    import random
    if random.random() < 0.05:
        return {
            "success": False,
            "status_code": 500,
            "error": "Simulated cloud API temporary unavailability"
        }
    
    # Simulate successful response
    cloud_data_id = f"cloud_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{random.randint(1000, 9999)}"
    
    return {
        "success": True,
        "status_code": 201 if "/alerts" in url else 200,
        "cloud_data_id": cloud_data_id,
        "processing_time": processing_time,
        "message": "Data received and processed by cloud infrastructure"
    }


def calculate_data_completeness(sensor_data) -> float:
    """
    Calculate data completeness score based on available sensor readings.
    
    Args:
        sensor_data: SensorData model instance
    
    Returns:
        float: Completeness score between 0.0 and 1.0
    """
    total_fields = 5  # temperature, heart_rate, bp_systolic, bp_diastolic, oxygen_saturation
    present_fields = 0
    
    if sensor_data.temperature is not None:
        present_fields += 1
    if sensor_data.heart_rate is not None:
        present_fields += 1
    if sensor_data.blood_pressure_systolic is not None:
        present_fields += 1
    if sensor_data.blood_pressure_diastolic is not None:
        present_fields += 1
    if sensor_data.oxygen_saturation is not None:
        present_fields += 1
    
    return present_fields / total_fields


def validate_health_readings(sensor_data) -> bool:
    """
    Validate health readings are within reasonable ranges.
    
    Args:
        sensor_data: SensorData model instance
    
    Returns:
        bool: True if all present readings are within valid ranges
    """
    # Define valid ranges for health metrics
    valid_ranges = {
        "temperature": (35.0, 42.0),  # Celsius
        "heart_rate": (30, 200),      # BPM
        "bp_systolic": (70, 250),     # mmHg
        "bp_diastolic": (40, 150),    # mmHg
        "oxygen_saturation": (70.0, 100.0)  # Percentage
    }
    
    # Check each present reading against valid range
    if sensor_data.temperature is not None:
        if not (valid_ranges["temperature"][0] <= sensor_data.temperature <= valid_ranges["temperature"][1]):
            return False
    
    if sensor_data.heart_rate is not None:
        if not (valid_ranges["heart_rate"][0] <= sensor_data.heart_rate <= valid_ranges["heart_rate"][1]):
            return False
    
    if sensor_data.blood_pressure_systolic is not None:
        if not (valid_ranges["bp_systolic"][0] <= sensor_data.blood_pressure_systolic <= valid_ranges["bp_systolic"][1]):
            return False
    
    if sensor_data.blood_pressure_diastolic is not None:
        if not (valid_ranges["bp_diastolic"][0] <= sensor_data.blood_pressure_diastolic <= valid_ranges["bp_diastolic"][1]):
            return False
    
    if sensor_data.oxygen_saturation is not None:
        if not (valid_ranges["oxygen_saturation"][0] <= sensor_data.oxygen_saturation <= valid_ranges["oxygen_saturation"][1]):
            return False
    
    return True


def batch_forward_to_cloud(sensor_data_list, batch_size: int = 10) -> Dict[str, Any]:
    """
    Forward multiple sensor data records in batch to optimize cloud communication.
    
    Implements batch forwarding strategy to reduce network overhead
    and improve efficiency for non-critical data transmission.
    
    Args:
        sensor_data_list: List of SensorData model instances
        batch_size: Maximum number of records per batch
    
    Returns:
        dict: Batch forwarding results with success/failure counts
    """
    logger.info(f"Starting batch forwarding of {len(sensor_data_list)} records")
    
    success_count = 0
    failure_count = 0
    results = []
    
    # Process records in batches
    for i in range(0, len(sensor_data_list), batch_size):
        batch = sensor_data_list[i:i + batch_size]
        
        try:
            # Prepare batch payload
            batch_payload = {
                "fog_node_id": "fog-node-01",
                "batch_timestamp": datetime.utcnow().isoformat(),
                "batch_size": len(batch),
                "sensor_records": [prepare_cloud_payload(record, "normal") for record in batch]
            }
            
            # Simulate batch API call
            batch_response = simulate_cloud_api_call(
                f"{CLOUD_API_CONFIG['base_url']}{CLOUD_API_CONFIG['endpoints']['batch_data']}",
                batch_payload,
                {"Content-Type": "application/json"}
            )
            
            if batch_response["success"]:
                success_count += len(batch)
                # Mark records as forwarded
                for record in batch:
                    record.is_forwarded_to_cloud = True
            else:
                failure_count += len(batch)
            
            results.append({
                "batch_index": i // batch_size,
                "batch_size": len(batch),
                "success": batch_response["success"],
                "response": batch_response
            })
            
        except Exception as e:
            logger.error(f"Batch forwarding failed for batch {i // batch_size}: {str(e)}")
            failure_count += len(batch)
            
            results.append({
                "batch_index": i // batch_size,
                "batch_size": len(batch),
                "success": False,
                "error": str(e)
            })
    
    # Commit database changes
    try:
        db.session.commit()
    except Exception as e:
        logger.error(f"Failed to commit batch forwarding status: {str(e)}")
    
    return {
        "total_records": len(sensor_data_list),
        "successful_forwards": success_count,
        "failed_forwards": failure_count,
        "success_rate": success_count / len(sensor_data_list) * 100 if sensor_data_list else 0,
        "batch_results": results
    }