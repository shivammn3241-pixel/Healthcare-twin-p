# shivam - Healthcare Digital Twins: Integrating Wearable Sensing, Artificial Intelligence, and Predictive Modeling for Precision Medicine

An advanced, real-time Healthcare Digital Twin platform combining simulated wearable multi-sensor telemetry, clinical AI analytics, physiological risk scoring, predictive trend forecasting, and an interactive glassmorphic dashboard.

---

## 🚀 Key Features

* **Multi-Patient Wearable Simulator:** Simulates realistic, noisy, and correlated biometrics (Heart Rate, SpO2, Skin Temp, Blood Pressure, Respiration Rate) for three distinct profiles:
  * **Alex Rivera (Athlete):** Diurnal patterns cycling between rest (HR ~52) and intense exertional states (HR ~150).
  * **Evelyn Chen (Cardiovascular Risk):** Experiences periodic cardiac events (tachycardia arrhythmias, hypoxic sleep desaturation dips, hypertensive crises).
  * **Marcus Johnson (Healthy Control):** Standard homeostatic diurnal fluctuations.
* **Clinical AI Diagnostics Engine:**
  * **Real-time Anomaly Detector:** Monitors incoming signals against clinical boundaries (Tachycardia, Bradycardia, Hypoxia, Hypertensive Crisis, Hyperthermia).
  * **System Risk Assessor:** Computes metrics (0-100%) for Cardiovascular Stress, Hypoxia Risk, Metabolic Fatigue, and Overall Health Twin Index.
  * ** AI Trend Forecaster:** Calculates linear regression gradients over rolling historical windows to project physiological states 4 hours into the future.
  * **Precision Medicine Suggestions:** Dynamically generates actionable clinical advice based on current physiological data.
* **Premium Glassmorphic Dashboard:** Live, dark-themed responsive single-page web dashboard using pure CSS and smooth animated elements, complete with live scrolling line charts (Chart.js) and SVG progress dials.
* **Persistent Telemetry Database:** Integrates an SQLite database layer to log all historical records.
* **Dockerized Orchestration:** Docker Compose configuration to spin up the entire multi-service platform with a single command.

---

## 📂 Project Directory Structure

```text
healthcare-twin-project/
├── backend/
│   ├── app.py           # FastAPI Web Application & API Gateways
│   ├── database.py      # SQLite Connection and Registry Seed
│   └── models.py        # Clinical AI Scoring, Anomaly & Forecasting Engine
├── frontend/
│   ├── index.html       # Dashboard HTML structure
│   ├── styles.css       # Custom Glassmorphic CSS Theme & Animations
│   └── app.js           # Client-side Polling, Charts & SVG Dials
├── simulator/
│   └── generator.py     # Multi-Patient Telemetry Streamer
├── Dockerfile           # Backend & Frontend Container Config
├── docker-compose.yml   # Multi-Container Orchestration
└── requirements.txt     # Python Dependencies
```

---

## 🛠️ How to Run the Project

### Option A: Running Locally (Python)

#### 1. Install Dependencies
Ensure you have Python 3.10+ installed. Install the required libraries using pip:
```bash
pip install -r requirements.txt
```

#### 2. Initialize and Run the Backend
Start the FastAPI server from the project root directory:
```bash
python -m backend.app
```
*The database file `healthcare_twin.db` will be initialized automatically in the `backend/` directory.*

#### 3. Start the Wearable Simulator
Open a new terminal window and start the streaming generator from the project root:
```bash
python -m simulator.generator
```

#### 4. Open the Web Dashboard
Open your web browser and navigate to:
```text
http://localhost:8000/
```

---

### Option B: Running with Docker Compose

Ensure Docker and Docker Compose are installed. Simply run the following command in the root folder:
```bash
docker-compose up --build
```
This builds the single-stage image and starts the `health_twin_backend` and `health_twin_simulator` containers together in a bridge network. Open `http://localhost:8000/` in your browser.

---

## ⚙️ API Reference

* **`GET /api/v1/patients`** - Returns the list of registered patients.
* **`GET /api/v1/patients/{uuid}/history`** - Retrieves the last 50 telemetry records for a patient (used to initialize frontend charts).
* **`GET /api/v1/patients/{uuid}/twin`** - Returns patient profile, latest biometrics, risk scores, 4h trend forecasts, and recommendations.
* **`POST /api/v1/telemetry`** - Ingests real-time metrics, executes anomaly detection, and saves to database.
* **`GET /api/v1/health`** - Basic gateway health check.
