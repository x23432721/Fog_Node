"""
Utility Functions for FogBus-Inspired Health Monitoring System
==============================================================

Helper functions for data validation, quality assessment, anomaly detection,
and other common operations in the fog node processing pipeline.

These utilities implement edge computing optimizations for efficient
real-time health data processing at the fog layer.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import statistics
import re

# Configure logging for utility operations
logger = logging.getLogger(__name__)

def validate_sensor_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate incoming sensor data for completeness and format correctness.
    
    Performs comprehensive validation of IoT sensor data before fog node processing,
    ensuring data integrity and identifying potential issues early in the pipeline.
    
    Args:
        data (dict): Raw sensor data from IoT device
    
    Returns:
        dict: Validation result with is_valid flag and error list
    """
    validation_result = {
        "is_valid": True,
        "errors": [],
        "warnings": []
    }
    
    # Required field validation
    required_fields = ["device_id"]
    for field in required_fields:
        if field not in data or not data[field]:
            validation_result["errors"].append(f"Missing required field: {field}")
            validation_result["is_valid"] = False
    
    # Device ID format validation
    if "device_id" in data:
        device_id = str(data["device_id"])
        if not re.match(r'^[a-zA-Z0-9_-]+$', device_id) or len(device_id) > 50:
            validation_result["errors"].append("Invalid device_id format")
            validation_result["is_valid"] = False
    
    # Timestamp validation
    if "timestamp" in data:
        try:
            timestamp_str = data["timestamp"]
            # Try parsing common timestamp formats
            if timestamp_str.endswith('Z'):
                datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            else:
                datetime.fromisoformat(timestamp_str)
        except (ValueError, TypeError):
            validation_result["errors"].append("Invalid timestamp format")
            validation_result["is_valid"] = False
    
    # Health metrics validation
    health_metrics = {
        "temperature": {"type": float, "min": 30.0, "max": 45.0},
        "heart_rate": {"type": int, "min": 20, "max": 250},
        "blood_pressure_systolic": {"type": int, "min": 60, "max": 300},
        "blood_pressure_diastolic": {"type": int, "min": 30, "max": 200},
        "oxygen_saturation": {"type": float, "min": 60.0, "max": 100.0}
    }
    
    for metric, constraints in health_metrics.items():
        if metric in data and data[metric] is not None:
            value = data[metric]
            
            # Type validation
            try:
                if constraints["type"] == int:
                    value = int(value)
                elif constraints["type"] == float:
                    value = float(value)
            except (ValueError, TypeError):
                validation_result["errors"].append(f"Invalid {metric} value type")
                validation_result["is_valid"] = False
                continue
            
            # Range validation
            if value < constraints["min"] or value > constraints["max"]:
                validation_result["warnings"].append(
                    f"{metric} value {value} outside normal range "
                    f"({constraints['min']}-{constraints['max']})"
                )
    
    # Blood pressure consistency check
    if ("blood_pressure_systolic" in data and "blood_pressure_diastolic" in data and
        data["blood_pressure_systolic"] is not None and data["blood_pressure_diastolic"] is not None):
        try:
            systolic = int(data["blood_pressure_systolic"])
            diastolic = int(data["blood_pressure_diastolic"])
            if systolic <= diastolic:
                validation_result["warnings"].append(
                    "Systolic blood pressure should be higher than diastolic"
                )
        except (ValueError, TypeError):
            pass  # Type errors already caught above
    
    # Patient ID validation (if provided)
    if "patient_id" in data and data["patient_id"]:
        patient_id = str(data["patient_id"])
        if len(patient_id) > 50:
            validation_result["errors"].append("Patient ID too long (max 50 characters)")
            validation_result["is_valid"] = False
    
    logger.debug(f"Validation completed for device {data.get('device_id')}: "
                f"Valid={validation_result['is_valid']}, "
                f"Errors={len(validation_result['errors'])}, "
                f"Warnings={len(validation_result['warnings'])}")
    
    return validation_result


def calculate_data_quality_score(data: Dict[str, Any]) -> float:
    """
    Calculate overall data quality score based on completeness, validity, and consistency.
    
    Implements fog computing quality assessment to determine data forwarding priority
    and processing confidence levels.
    
    Args:
        data (dict): Sensor data to assess
    
    Returns:
        float: Quality score between 0.0 (poor) and 1.0 (excellent)
    """
    quality_components = {
        "completeness": 0.0,
        "validity": 0.0,
        "consistency": 0.0,
        "timeliness": 0.0
    }
    
    # Completeness assessment (40% of total score)
    health_fields = ["temperature", "heart_rate", "blood_pressure_systolic", 
                    "blood_pressure_diastolic", "oxygen_saturation"]
    present_fields = sum(1 for field in health_fields if field in data and data[field] is not None)
    quality_components["completeness"] = present_fields / len(health_fields)
    
    # Validity assessment (30% of total score)
    valid_readings = 0
    total_readings = 0
    
    health_ranges = {
        "temperature": (35.0, 42.0),
        "heart_rate": (40, 180),
        "blood_pressure_systolic": (80, 200),
        "blood_pressure_diastolic": (50, 120),
        "oxygen_saturation": (85.0, 100.0)
    }
    
    for field, (min_val, max_val) in health_ranges.items():
        if field in data and data[field] is not None:
            total_readings += 1
            try:
                value = float(data[field])
                if min_val <= value <= max_val:
                    valid_readings += 1
            except (ValueError, TypeError):
                pass
    
    quality_components["validity"] = valid_readings / total_readings if total_readings > 0 else 0
    
    # Consistency assessment (20% of total score)
    consistency_score = 1.0
    
    # Check blood pressure consistency
    if ("blood_pressure_systolic" in data and "blood_pressure_diastolic" in data and
        data["blood_pressure_systolic"] is not None and data["blood_pressure_diastolic"] is not None):
        try:
            systolic = float(data["blood_pressure_systolic"])
            diastolic = float(data["blood_pressure_diastolic"])
            if systolic <= diastolic:
                consistency_score -= 0.3
        except (ValueError, TypeError):
            consistency_score -= 0.2
    
    # Check for extreme value combinations
    if ("heart_rate" in data and "temperature" in data and
        data["heart_rate"] is not None and data["temperature"] is not None):
        try:
            heart_rate = float(data["heart_rate"])
            temperature = float(data["temperature"])
            # Very high fever with very low heart rate is inconsistent
            if temperature > 39.0 and heart_rate < 50:
                consistency_score -= 0.2
        except (ValueError, TypeError):
            pass
    
    quality_components["consistency"] = max(0.0, consistency_score)
    
    # Timeliness assessment (10% of total score)
    if "timestamp" in data:
        try:
            if data["timestamp"].endswith('Z'):
                timestamp = datetime.fromisoformat(data["timestamp"].replace('Z', '+00:00'))
            else:
                timestamp = datetime.fromisoformat(data["timestamp"])
            
            time_diff = abs((datetime.utcnow().replace(tzinfo=None) - 
                           timestamp.replace(tzinfo=None)).total_seconds())
            
            # Perfect score for data within 5 minutes, declining after that
            if time_diff <= 300:  # 5 minutes
                quality_components["timeliness"] = 1.0
            elif time_diff <= 3600:  # 1 hour
                quality_components["timeliness"] = 0.8
            elif time_diff <= 86400:  # 24 hours
                quality_components["timeliness"] = 0.5
            else:
                quality_components["timeliness"] = 0.2
        except (ValueError, TypeError):
            quality_components["timeliness"] = 0.5  # Neutral score for unparseable timestamps
    else:
        quality_components["timeliness"] = 0.9  # High score for current timestamp
    
    # Calculate weighted total score
    total_score = (
        quality_components["completeness"] * 0.4 +
        quality_components["validity"] * 0.3 +
        quality_components["consistency"] * 0.2 +
        quality_components["timeliness"] * 0.1
    )
    
    logger.debug(f"Quality assessment: Completeness={quality_components['completeness']:.2f}, "
                f"Validity={quality_components['validity']:.2f}, "
                f"Consistency={quality_components['consistency']:.2f}, "
                f"Timeliness={quality_components['timeliness']:.2f}, "
                f"Total={total_score:.2f}")
    
    return round(total_score, 3)


def detect_anomaly(data: Dict[str, Any]) -> bool:
    """
    Detect potential anomalies in health sensor data using simple threshold-based rules.
    
    Implements lightweight anomaly detection suitable for fog node edge processing,
    identifying readings that may require immediate attention or cloud analysis.
    
    Args:
        data (dict): Sensor data to analyze
    
    Returns:
        bool: True if anomaly detected, False otherwise
    """
    anomaly_detected = False
    anomaly_reasons = []
    
    # Critical threshold values for health metrics
    critical_thresholds = {
        "temperature": {"low": 35.0, "high": 40.0},
        "heart_rate": {"low": 50, "high": 120},
        "blood_pressure_systolic": {"low": 90, "high": 180},
        "blood_pressure_diastolic": {"low": 60, "high": 110},
        "oxygen_saturation": {"low": 90.0, "high": 100.0}
    }
    
    # Check individual metrics against critical thresholds
    for metric, thresholds in critical_thresholds.items():
        if metric in data and data[metric] is not None:
            try:
                value = float(data[metric])
                
                if value < thresholds["low"]:
                    anomaly_detected = True
                    anomaly_reasons.append(f"{metric} critically low: {value}")
                elif value > thresholds["high"]:
                    anomaly_detected = True
                    anomaly_reasons.append(f"{metric} critically high: {value}")
                    
            except (ValueError, TypeError):
                # Invalid values are also anomalies
                anomaly_detected = True
                anomaly_reasons.append(f"Invalid {metric} value: {data[metric]}")
    
    # Check for dangerous combinations
    if ("heart_rate" in data and "blood_pressure_systolic" in data and
        data["heart_rate"] is not None and data["blood_pressure_systolic"] is not None):
        try:
            heart_rate = float(data["heart_rate"])
            bp_systolic = float(data["blood_pressure_systolic"])
            
            # Extremely high heart rate with low blood pressure (shock?)
            if heart_rate > 130 and bp_systolic < 90:
                anomaly_detected = True
                anomaly_reasons.append("Possible shock pattern: high HR, low BP")
                
        except (ValueError, TypeError):
            pass
    
    # Check temperature and heart rate correlation
    if ("temperature" in data and "heart_rate" in data and
        data["temperature"] is not None and data["heart_rate"] is not None):
        try:
            temperature = float(data["temperature"])
            heart_rate = float(data["heart_rate"])
            
            # High fever with very low heart rate is concerning
            if temperature > 39.0 and heart_rate < 60:
                anomaly_detected = True
                anomaly_reasons.append("High fever with bradycardia")
                
        except (ValueError, TypeError):
            pass
    
    if anomaly_detected:
        logger.warning(f"Anomaly detected in sensor data from device {data.get('device_id')}: "
                      f"{', '.join(anomaly_reasons)}")
    
    return anomaly_detected


def format_health_summary(data: Dict[str, Any]) -> str:
    """
    Format sensor data into human-readable health summary.
    
    Args:
        data (dict): Sensor data
    
    Returns:
        str: Formatted health summary string
    """
    summary_parts = []
    
    if data.get("temperature"):
        temp_c = data["temperature"]
        temp_f = (temp_c * 9/5) + 32
        summary_parts.append(f"Temperature: {temp_c:.1f}°C ({temp_f:.1f}°F)")
    
    if data.get("heart_rate"):
        summary_parts.append(f"Heart Rate: {data['heart_rate']} BPM")
    
    if data.get("blood_pressure_systolic") and data.get("blood_pressure_diastolic"):
        summary_parts.append(f"Blood Pressure: {data['blood_pressure_systolic']}/{data['blood_pressure_diastolic']} mmHg")
    
    if data.get("oxygen_saturation"):
        summary_parts.append(f"Oxygen Saturation: {data['oxygen_saturation']}%")
    
    return "; ".join(summary_parts) if summary_parts else "No health metrics available"


def calculate_health_risk_score(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate overall health risk score based on sensor readings.
    
    Args:
        data (dict): Sensor data
    
    Returns:
        dict: Risk assessment with score and factors
    """
    risk_factors = []
    risk_score = 0.0
    
    # Temperature risk assessment
    if data.get("temperature"):
        temp = data["temperature"]
        if temp < 36.0:
            risk_score += 0.3
            risk_factors.append("Hypothermia risk")
        elif temp > 38.5:
            risk_score += 0.4
            risk_factors.append("Fever")
        elif temp > 40.0:
            risk_score += 0.8
            risk_factors.append("High fever")
    
    # Heart rate risk assessment
    if data.get("heart_rate"):
        hr = data["heart_rate"]
        if hr < 50:
            risk_score += 0.4
            risk_factors.append("Bradycardia")
        elif hr > 100:
            risk_score += 0.3
            risk_factors.append("Tachycardia")
        elif hr > 150:
            risk_score += 0.7
            risk_factors.append("Severe tachycardia")
    
    # Blood pressure risk assessment
    if data.get("blood_pressure_systolic") and data.get("blood_pressure_diastolic"):
        systolic = data["blood_pressure_systolic"]
        diastolic = data["blood_pressure_diastolic"]
        
        if systolic > 180 or diastolic > 120:
            risk_score += 0.8
            risk_factors.append("Hypertensive crisis")
        elif systolic > 140 or diastolic > 90:
            risk_score += 0.4
            risk_factors.append("Hypertension")
        elif systolic < 90:
            risk_score += 0.5
            risk_factors.append("Hypotension")
    
    # Oxygen saturation risk assessment
    if data.get("oxygen_saturation"):
        spo2 = data["oxygen_saturation"]
        if spo2 < 90:
            risk_score += 0.8
            risk_factors.append("Critical hypoxemia")
        elif spo2 < 95:
            risk_score += 0.4
            risk_factors.append("Mild hypoxemia")
    
    # Cap risk score at 1.0
    risk_score = min(risk_score, 1.0)
    
    # Determine risk level
    if risk_score >= 0.8:
        risk_level = "Critical"
    elif risk_score >= 0.6:
        risk_level = "High"
    elif risk_score >= 0.3:
        risk_level = "Moderate"
    else:
        risk_level = "Low"
    
    return {
        "risk_score": round(risk_score, 2),
        "risk_level": risk_level,
        "risk_factors": risk_factors,
        "requires_immediate_attention": risk_score >= 0.7
    }


def sanitize_device_id(device_id: str) -> str:
    """
    Sanitize device ID for safe database storage and logging.
    
    Args:
        device_id (str): Raw device identifier
    
    Returns:
        str: Sanitized device ID
    """
    if not device_id:
        return "unknown_device"
    
    # Remove non-alphanumeric characters except hyphens and underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_-]', '', str(device_id))
    
    # Limit length
    sanitized = sanitized[:50]
    
    # Ensure not empty
    if not sanitized:
        return "invalid_device_id"
    
    return sanitized


def log_processing_metrics(operation: str, duration_ms: int, success: bool, **kwargs):
    """
    Log fog node processing metrics for monitoring and optimization.
    
    Args:
        operation (str): Name of the operation performed
        duration_ms (int): Duration in milliseconds
        success (bool): Whether operation succeeded
        **kwargs: Additional metrics to log
    """
    log_level = logging.INFO if success else logging.WARNING
    
    log_message = f"Fog Node Metric - Operation: {operation}, " \
                 f"Duration: {duration_ms}ms, Success: {success}"
    
    if kwargs:
        metrics_str = ", ".join([f"{k}: {v}" for k, v in kwargs.items()])
        log_message += f", {metrics_str}"
    
    logger.log(log_level, log_message)