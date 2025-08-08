# FogBus-Inspired Health Monitoring Fog Node

A Python Flask backend implementation inspired by the research paper **"FogBus: A Lightweight Framework for Edge and Fog Computing"** (IEEE, 2020). This system simulates a **Fog Node** in an IoT + Fog + Cloud architecture for real-time health monitoring.

## 🏗️ System Architecture

```
IoT Health Sensors → Fog Node (This Backend) → Cloud Infrastructure
                            ↕
                      Local Database
```

The fog node serves as an intelligent edge processing layer that:
- Receives data from IoT health monitoring devices
- Performs local validation and quality assessment
- Stores data in a lightweight SQLite database
- Applies anomaly detection algorithms
- Selectively forwards critical data to cloud infrastructure

## 🚀 Features

### Core Fog Computing Capabilities
- **Real-time Data Ingestion**: RESTful API for IoT sensor data
- **Edge Processing**: Local validation, quality scoring, and anomaly detection
- **Selective Cloud Forwarding**: Intelligent data routing based on criticality
- **Local Storage**: SQLite database for edge data persistence
- **Quality Assessment**: Multi-factor data quality scoring
- **Health Risk Analysis**: Real-time health risk evaluation

### API Endpoints
- `POST /api/sensor-data` - Accept new sensor readings from IoT devices
- `GET /api/sensor-data/latest` - Retrieve recent sensor data
- `GET /api/sensor-data/<id>` - Get specific sensor record by ID
- `GET /api/status` - Comprehensive fog node health and metrics
- `GET /health` - Basic system health check

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- SQLite (included with Python)

## 🛠️ Installation & Setup

### 1. Clone or Download Project Files
```bash
# If using git
git clone <repository-url>
cd fogbus-health-monitoring

# Or extract the provided files to a directory
```

### 2. Create Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\\Scripts\\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Initialize Database
```bash
# The database will be automatically created when you first run the application
python app.py
```

## 🚀 Running the Application

### Development Mode
```bash
python app.py
```

The fog node will start on `http://localhost:5000`

### Production Mode (using Gunicorn)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📡 API Usage Examples

### 1. Submit Sensor Data
```bash
curl -X POST http://localhost:5000/api/sensor-data \\
  -H "Content-Type: application/json" \\
  -d '{
    "device_id": "health_monitor_001",
    "patient_id": "patient_123",
    "timestamp": "2024-01-15T10:30:00Z",
    "temperature": 37.2,
    "heart_rate": 72,
    "blood_pressure_systolic": 120,
    "blood_pressure_diastolic": 80,
    "oxygen_saturation": 98.5
  }'
```

### 2. Get Latest Sensor Data
```bash
curl http://localhost:5000/api/sensor-data/latest?limit=5
```

### 3. Check System Status
```bash
curl http://localhost:5000/api/status
```

### 4. Health Check
```bash
curl http://localhost:5000/health
```

## 📊 Data Model

### Sensor Data Fields
- **device_id**: Unique identifier for IoT device
- **patient_id**: Optional patient identifier
- **timestamp**: When the reading was taken
- **temperature**: Body temperature (Celsius)
- **heart_rate**: Heart rate (BPM)
- **blood_pressure_systolic/diastolic**: Blood pressure (mmHg)
- **oxygen_saturation**: Blood oxygen level (%)
- **additional_data**: JSON field for extensible sensor data

### Quality Metrics
- **data_quality_score**: Calculated quality score (0.0-1.0)
- **is_anomaly**: Boolean flag for anomaly detection
- **processing_status**: Processing state tracking
- **is_forwarded_to_cloud**: Cloud forwarding status

## 🧠 Fog Computing Logic

### Data Quality Assessment
The system calculates quality scores based on:
- **Completeness** (40%): How many sensor fields are present
- **Validity** (30%): Are values within reasonable health ranges
- **Consistency** (20%): Do related values make sense together
- **Timeliness** (10%): How recent is the data

### Anomaly Detection
Simple threshold-based detection for:
- Critical vital sign values outside safe ranges
- Inconsistent combinations (e.g., high fever + low heart rate)
- Invalid or corrupt sensor readings

### Cloud Forwarding Strategy
Data is forwarded to cloud when:
- Data quality score ≥ 0.7 (high quality)
- Anomaly detected (requires immediate analysis)
- Explicit critical priority flag set
- Batch forwarding for efficiency

## 📁 Project Structure

```
├── app.py                 # Main Flask application
├── models.py              # SQLAlchemy database models
├── routes.py              # API endpoint definitions
├── cloud_forwarder.py     # Cloud communication logic
├── utils.py               # Validation and utility functions
├── requirements.txt       # Python dependencies
├── README.md             # This documentation
└── fog_node.db           # SQLite database (created automatically)
```

## 🔧 Configuration

### Database Configuration
- Default: SQLite database (`fog_node.db`)
- Location: Same directory as application
- Auto-created on first run

### Cloud API Configuration
Edit `cloud_forwarder.py` to configure:
- Cloud API endpoints
- Authentication credentials  
- Retry policies
- Timeout settings

### Logging Configuration
- Application logs: `fog_node.log`
- Console output: Enabled in development
- Log levels: INFO for normal operations, DEBUG for detailed tracing

## 🏥 Health Monitoring Context

This fog node is designed for IoT health monitoring scenarios where:
- Multiple wearable/IoT devices collect vital signs
- Real-time processing is required for safety
- Network connectivity to cloud may be intermittent
- Local processing reduces latency and bandwidth usage
- Critical health events need immediate detection

### Supported Health Metrics
- **Temperature**: Body temperature monitoring
- **Heart Rate**: Continuous cardiac monitoring  
- **Blood Pressure**: Hypertension/hypotension detection
- **Oxygen Saturation**: Respiratory health tracking
- **Extensible**: Additional sensors via JSON fields

## 🔍 Monitoring & Observability

### System Metrics Available
- Total sensor records processed
- Data quality distribution
- Anomaly detection rates
- Cloud forwarding success rates
- Active device counts
- Processing latency metrics

### Health Checks
- Database connectivity
- API responsiveness
- Recent activity levels
- Error rates and patterns

## 🛡️ Security Considerations

For production deployment, consider:
- API authentication and authorization
- HTTPS/TLS encryption
- Input sanitization (implemented)
- Rate limiting
- Database security
- Network security between fog and cloud layers

## 🧪 Testing

### Run Unit Tests
```bash
pytest tests/
```

### Manual API Testing
Use the provided curl examples or tools like Postman to test endpoints.

### Load Testing
For production readiness, perform load testing with realistic IoT data volumes.

## 🔮 Future Enhancements

- **Machine Learning**: Advanced anomaly detection using ML models
- **Time Series Analysis**: Trend detection and prediction
- **Multi-tenant Support**: Multiple patient/organization isolation
- **Real-time Alerts**: WebSocket or push notification integration
- **Data Encryption**: End-to-end encryption for sensitive health data
- **Kubernetes Deployment**: Container orchestration for scalability

## 📚 Research Context

This implementation is inspired by the FogBus framework principles:
- **Edge Processing**: Computation close to data sources
- **Selective Offloading**: Smart decisions about cloud forwarding
- **Lightweight Architecture**: Minimal resource requirements
- **Real-time Capabilities**: Low-latency processing for critical applications

---

**Note**: This is a simulation/prototype system. For actual healthcare applications, ensure compliance with relevant regulations (HIPAA, GDPR, etc.) and implement appropriate security measures.