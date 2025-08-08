/**
 * API service for FogBus Health Monitoring Frontend
 * Handles communication with the Flask backend fog node
 */

// Configuration
const API_BASE_URL = 'http://localhost:5000/api';
const HEALTH_CHECK_URL = 'http://localhost:5000/health';

// Types based on backend models
export interface SensorData {
  id?: number;
  device_id: string;
  device_type?: string;
  patient_id?: string;
  timestamp?: string;
  received_at?: string;
  temperature?: number;
  heart_rate?: number;
  blood_pressure_systolic?: number;
  blood_pressure_diastolic?: number;
  oxygen_saturation?: number;
  data_quality_score?: number;
  is_anomaly?: boolean;
  processing_status?: string;
  fog_node_id?: string;
  is_forwarded_to_cloud?: boolean;
  additional_data?: any;
}

export interface SystemStatus {
  status: string;
  fog_node_id: string;
  timestamp: string;
  system_info: {
    service: string;
    version: string;
    architecture: string;
    uptime_check: string;
  };
  database: {
    connected: boolean;
    total_records: number;
    total_devices: number;
    total_forwarded: number;
    forwarding_rate_percent: number;
    latest_record: string | null;
  };
  recent_activity_24h: {
    new_records: number;
    active_devices: number;
    forwarded_to_cloud: number;
    average_data_quality: number;
    anomalies_detected: number;
    anomaly_rate_percent: number;
  };
  fog_capabilities: {
    data_ingestion: string;
    edge_processing: string;
    local_storage: string;
    cloud_forwarding: string;
    anomaly_detection: string;
    data_validation: string;
  };
  performance_metrics: {
    processing_latency: string;
    storage_utilization: string;
    api_responsiveness: string;
  };
}

export interface HealthCheck {
  status: string;
  timestamp: string;
  fog_node_id: string;
  database_status: string;
  service: string;
}

export interface SensorDataResponse {
  status: string;
  message: string;
  fog_node_id: string;
  processing_timestamp: string;
  sensor_data_id: number;
  data_quality_score: number;
  anomaly_detected: boolean;
  forwarded_to_cloud: boolean;
  edge_processing: {
    validation_passed: boolean;
    quality_assessment: string;
    anomaly_detection: string;
    local_storage: string;
  };
  cloud_forwarding?: any;
}

export interface LatestDataResponse {
  status: string;
  fog_node_id: string;
  query_timestamp: string;
  filters: {
    limit: number;
    device_id: string | null;
    include_forwarded: boolean;
  };
  records_returned: number;
  sensor_data: SensorData[];
}

// API client class
class FogNodeAPI {
  private baseURL: string;
  private healthURL: string;

  constructor() {
    this.baseURL = API_BASE_URL;
    this.healthURL = HEALTH_CHECK_URL;
  }

  // Generic request handler with error handling
  private async request<T>(
    endpoint: string, 
    options: RequestInit = {}
  ): Promise<T> {
    const url = endpoint.startsWith('http') ? endpoint : `${this.baseURL}${endpoint}`;
    
    const config: RequestInit = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(
          errorData.error || 
          errorData.message || 
          `HTTP ${response.status}: ${response.statusText}`
        );
      }

      return await response.json();
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('Network request failed');
    }
  }

  // Health check endpoint
  async healthCheck(): Promise<HealthCheck> {
    return this.request<HealthCheck>(this.healthURL);
  }

  // Get system status
  async getSystemStatus(): Promise<SystemStatus> {
    return this.request<SystemStatus>('/status');
  }

  // Submit new sensor data
  async submitSensorData(data: Omit<SensorData, 'id'>): Promise<SensorDataResponse> {
    return this.request<SensorDataResponse>('/sensor-data', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Get latest sensor data
  async getLatestSensorData(
    limit: number = 10,
    deviceId?: string,
    includeForwarded: boolean = true
  ): Promise<LatestDataResponse> {
    const params = new URLSearchParams({
      limit: limit.toString(),
      include_forwarded: includeForwarded.toString(),
    });

    if (deviceId) {
      params.append('device_id', deviceId);
    }

    return this.request<LatestDataResponse>(`/sensor-data/latest?${params}`);
  }

  // Get specific sensor data by ID
  async getSensorDataById(id: number): Promise<{
    status: string;
    fog_node_id: string;
    sensor_data: SensorData;
    cloud_forwarding_history: any[];
  }> {
    return this.request(`/sensor-data/${id}`);
  }
}

// Create singleton instance
export const fogNodeAPI = new FogNodeAPI();

// Utility functions for data formatting
export const formatTimestamp = (timestamp: string): string => {
  return new Date(timestamp).toLocaleString();
};

export const getHealthStatus = (score: number): {
  status: string;
  color: string;
  bgColor: string;
} => {
  if (score >= 0.8) {
    return {
      status: 'Excellent',
      color: 'text-health-excellent',
      bgColor: 'bg-health-excellent/10',
    };
  } else if (score >= 0.6) {
    return {
      status: 'Good',
      color: 'text-health-good',
      bgColor: 'bg-health-good/10',
    };
  } else if (score >= 0.4) {
    return {
      status: 'Warning',
      color: 'text-health-warning',
      bgColor: 'bg-health-warning/10',
    };
  } else {
    return {
      status: 'Critical',
      color: 'text-health-critical',
      bgColor: 'bg-health-critical/10',
    };
  }
};

export const formatHealthMetrics = (data: SensorData): {
  temperature?: string;
  heartRate?: string;
  bloodPressure?: string;
  oxygenSaturation?: string;
} => {
  const result: any = {};

  if (data.temperature !== undefined && data.temperature !== null) {
    const fahrenheit = (data.temperature * 9/5) + 32;
    result.temperature = `${data.temperature.toFixed(1)}°C (${fahrenheit.toFixed(1)}°F)`;
  }

  if (data.heart_rate !== undefined && data.heart_rate !== null) {
    result.heartRate = `${data.heart_rate} BPM`;
  }

  if (data.blood_pressure_systolic && data.blood_pressure_diastolic) {
    result.bloodPressure = `${data.blood_pressure_systolic}/${data.blood_pressure_diastolic} mmHg`;
  }

  if (data.oxygen_saturation !== undefined && data.oxygen_saturation !== null) {
    result.oxygenSaturation = `${data.oxygen_saturation.toFixed(1)}%`;
  }

  return result;
};

// Connection status checker
export const checkConnection = async (): Promise<boolean> => {
  try {
    await fogNodeAPI.healthCheck();
    return true;
  } catch {
    return false;
  }
};