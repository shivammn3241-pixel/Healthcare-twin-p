from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import os

from backend.database import init_db, get_patients, get_patient, insert_telemetry, get_telemetry_history
from backend.models import detect_anomalies, calculate_risk_scores, forecast_trends_and_recommend

# Initialize FastAPI
app = FastAPI(title="shivam- Healthcare Digital Twins: Integrating Wearable Sensing, Artificial Intelligence, and Predictive Modeling for Precision Medicine")

# Allow CORS for local debugging if components are run on different ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()
    print("FastAPI startup: Database initialized successfully.")

# Pydantic Schemas
class TelemetryData(BaseModel):
    heart_rate_bpm: float
    blood_oxygen_spo2: float
    skin_temp_celsius: float
    systolic_bp: float
    diastolic_bp: float
    respiration_rate: float
    activity_mode: str

class IngestionPayload(BaseModel):
    device_id: str
    patient_uuid: str
    timestamp: str
    telemetry: TelemetryData

# API Endpoints
@app.get("/api/v1/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat() + "Z"}

@app.get("/api/v1/patients")
def api_get_patients():
    try:
        return get_patients()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch patients: {str(e)}")

@app.get("/api/v1/patients/{uuid}/history")
def api_get_history(uuid: str, limit: int = 50):
    try:
        patient = get_patient(uuid)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        history = get_telemetry_history(uuid, limit=limit)
        return history
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/patients/{uuid}/twin")
def api_get_twin(uuid: str):
    try:
        patient = get_patient(uuid)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
            
        # Get recent history for trend forecasting (last 15 points)
        history = get_telemetry_history(uuid, limit=15)
        
        if not history:
            return {
                "patient": patient,
                "latest_telemetry": None,
                "risk_scores": {
                    "cardiovascular_stress": 0.0,
                    "hypoxia_risk": 0.0,
                    "fatigue_score": 0.0,
                    "health_index": 100.0
                },
                "forecast": {
                    "forecast_text": "Waiting for wearable stream telemetry to initialize digital twin.",
                    "predictions": None,
                    "recommendations": ["No telemetry streamed yet. Power on wearable device simulator."]
                }
            }
            
        latest = history[-1]
        
        # Calculate risk scores on latest metrics
        risks = calculate_risk_scores(latest)
        
        # Calculate trends and clinical recommendations
        forecast_data = forecast_trends_and_recommend(history, latest)
        
        return {
            "patient": patient,
            "latest_telemetry": latest,
            "risk_scores": risks,
            "forecast": forecast_data
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/telemetry")
async def ingest_telemetry(payload: IngestionPayload):
    try:
        # Check if patient exists
        patient = get_patient(payload.patient_uuid)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient does not exist in registry.")
            
        # Run real-time anomaly check
        telemetry_dict = payload.telemetry.dict()
        anomaly_flag, anomaly_type = detect_anomalies(telemetry_dict)
        
        # Save to database
        insert_telemetry(
            patient_uuid=payload.patient_uuid,
            timestamp=payload.timestamp,
            heart_rate=payload.telemetry.heart_rate_bpm,
            spo2=payload.telemetry.blood_oxygen_spo2,
            skin_temp=payload.telemetry.skin_temp_celsius,
            systolic_bp=payload.telemetry.systolic_bp,
            diastolic_bp=payload.telemetry.diastolic_bp,
            respiration_rate=payload.telemetry.respiration_rate,
            activity_mode=payload.telemetry.activity_mode,
            anomaly_flag=anomaly_flag,
            anomaly_type=anomaly_type if anomaly_flag else None
        )
        
        # Console output for local tracking (No emojis to avoid CP1252/Windows encoding errors)
        print(f"Ingested: Patient {payload.patient_uuid[:8]} | HR: {payload.telemetry.heart_rate_bpm} | Anomaly: {anomaly_flag} ({anomaly_type or 'None'})")
        
        return {
            "status": "success",
            "anomaly_flag": anomaly_flag,
            "anomaly_type": anomaly_type
        }
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

# Mount the static frontend. Ensure 'frontend' directory exists.
# We mount this last so that API routes are prioritized.
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if not os.path.exists(FRONTEND_DIR):
    os.makedirs(FRONTEND_DIR)

app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    # Run server locally on port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
