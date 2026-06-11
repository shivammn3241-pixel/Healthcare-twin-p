import time
import random
import requests
import math
from datetime import datetime

# Patient configurations matching database seeding
PATIENTS = [
    {
        "uuid": "e3b0c442-98fc-11ee-b9d1-0242ac120002",
        "name": "Sammith",
        "profile": "Athlete",
        "base_hr": 52.0,
        "base_spo2": 99.2,
        "base_temp": 36.2,
        "base_sys": 110.0,
        "base_dia": 70.0,
        "base_rr": 12.0
    },
    {
        "uuid": "a9d4c281-a67b-4df2-a398-4c919d381014",
        "name": "Balali",
        "profile": "Cardiovascular Risk",
        "base_hr": 78.0,
        "base_spo2": 96.5,
        "base_temp": 36.8,
        "base_sys": 138.0,
        "base_dia": 86.0,
        "base_rr": 17.0
    },
    {
        "uuid": "b8c47f9a-1c88-444a-9d7a-cfb3d2bfa03e",
        "name": "Ashish",
        "profile": "Healthy Control",
        "base_hr": 70.0,
        "base_spo2": 98.4,
        "base_temp": 36.6,
        "base_sys": 118.0,
        "base_dia": 78.0,
        "base_rr": 15.0
    }
]

import os

SERVER_URL = os.getenv("SERVER_URL", "http://localhost:8000/api/v1/telemetry")
DEVICE_ID = "W-DEV-HEALTH-99"

def generate_patient_telemetry(patient, tick):
    uuid = patient["uuid"]
    profile = patient["profile"]
    
    # 1. Athlete Simulation (Cycles between Rest and Exercise)
    if profile == "Athlete":
        # Exercise cycle: 60s active, 90s resting. Cycle length is 75 ticks (150 seconds)
        cycle_tick = tick % 75
        is_exercising = 20 <= cycle_tick <= 50 # 30 ticks (60s) of exercise
        
        if is_exercising:
            # Ramping up heart rate and breathing
            progress = (cycle_tick - 20) / 30.0 # 0.0 to 1.0
            # Sine curve for smooth ramp up and down
            intensity = math.sin(progress * math.pi)
            
            hr = patient["base_hr"] + (intensity * 95) + random.normalvariate(0, 2)
            spo2 = patient["base_spo2"] - (intensity * 1.5) + random.normalvariate(0, 0.1)
            temp = patient["base_temp"] + (intensity * 0.9) + random.normalvariate(0, 0.03)
            sys_bp = patient["base_sys"] + (intensity * 40) + random.normalvariate(0, 3)
            dia_bp = patient["base_dia"] + (intensity * 8) + random.normalvariate(0, 2)
            rr = patient["base_rr"] + (intensity * 14) + random.normalvariate(0, 0.5)
            activity = "active"
        else:
            # Resting state
            hr = patient["base_hr"] + random.normalvariate(0, 1.2)
            spo2 = patient["base_spo2"] + random.normalvariate(0, 0.1)
            temp = patient["base_temp"] + random.normalvariate(0, 0.02)
            sys_bp = patient["base_sys"] + random.normalvariate(0, 2)
            dia_bp = patient["base_dia"] + random.normalvariate(0, 1.5)
            rr = patient["base_rr"] + random.normalvariate(0, 0.3)
            activity = "sedentary"
            
    # 2. Cardiovascular Risk Patient Simulation (Occasional cardiac / hypoxia episodes)
    elif profile == "Cardiovascular Risk":
        activity = "sedentary"
        # Base values with minor random noise
        hr = patient["base_hr"] + random.normalvariate(0, 1.5)
        spo2 = patient["base_spo2"] + random.normalvariate(0, 0.25)
        temp = patient["base_temp"] + random.normalvariate(0, 0.04)
        sys_bp = patient["base_sys"] + random.normalvariate(0, 3)
        dia_bp = patient["base_dia"] + random.normalvariate(0, 2)
        rr = patient["base_rr"] + random.normalvariate(0, 0.4)
        
        # Periodic Anomaly Injectors
        # Cycle 1: Hypertensive Crisis (Every 80 ticks / 160s, lasts 8 ticks / 16s)
        if 40 <= (tick % 80) <= 48:
            sys_bp += 45 + random.randint(5, 10)
            dia_bp += 25 + random.randint(3, 8)
            hr += 15 + random.randint(2, 5)
            
        # Cycle 2: Tachycardia / Arrhythmia (Every 110 ticks, lasts 10 ticks)
        elif 80 <= (tick % 110) <= 90:
            hr += 55 + random.randint(5, 15)
            rr += 6 + random.randint(1, 3)
            
        # Cycle 3: Hypoxia desaturation (Every 150 ticks, lasts 12 ticks)
        elif 120 <= (tick % 150) <= 132:
            spo2 -= 6 + random.uniform(1, 3)
            rr += 8 + random.randint(1, 4)
            hr += 20 + random.randint(2, 6)

    # 3. Healthy Control Simulation (Standard baseline homeostatic fluctuations)
    else:
        # Standard diurnal variance modeled via slow sine wave
        diurnal_offset = 5.0 * math.sin(tick / 50.0)
        
        hr = patient["base_hr"] + diurnal_offset + random.normalvariate(0, 1.0)
        spo2 = patient["base_spo2"] + random.normalvariate(0, 0.15)
        temp = patient["base_temp"] + (0.1 * math.sin(tick / 30.0)) + random.normalvariate(0, 0.02)
        sys_bp = patient["base_sys"] + (3.0 * math.sin(tick / 40.0)) + random.normalvariate(0, 1.8)
        dia_bp = patient["base_dia"] + (1.5 * math.sin(tick / 40.0)) + random.normalvariate(0, 1.2)
        rr = patient["base_rr"] + random.normalvariate(0, 0.4)
        activity = "sedentary"
        
        # Very rare light activity state (every 140 ticks, lasts 15 ticks)
        if 50 <= (tick % 140) <= 65:
            hr += 25 + random.randint(2, 8)
            sys_bp += 15 + random.randint(2, 5)
            rr += 4
            activity = "active"

    # Caps and roundings
    hr = round(max(30.0, hr), 1)
    spo2 = round(min(100.0, max(50.0, spo2)), 1)
    temp = round(temp, 1)
    sys_bp = round(sys_bp, 1)
    dia_bp = round(dia_bp, 1)
    rr = round(max(4.0, rr), 1)

    payload = {
        "device_id": DEVICE_ID,
        "patient_uuid": uuid,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "telemetry": {
            "heart_rate_bpm": hr,
            "blood_oxygen_spo2": spo2,
            "skin_temp_celsius": temp,
            "systolic_bp": sys_bp,
            "diastolic_bp": dia_bp,
            "respiration_rate": rr,
            "activity_mode": activity
        }
    }
    return payload

if __name__ == "__main__":
    print("Starting Healthcare Digital Twin Wearable Simulator...")
    print("Broadcasting real-time biometrics for registered patients.")
    print("Target server: " + SERVER_URL)
    print("Press Ctrl+C to terminate.")
    
    tick = 0
    try:
        while True:
            # Generate and send telemetry for all patients every tick
            for patient in PATIENTS:
                data = generate_patient_telemetry(patient, tick)
                try:
                    response = requests.post(SERVER_URL, json=data, timeout=1.5)
                    server_response = response.json()
                    
                    status = response.status_code
                    anomaly = server_response.get("anomaly_flag", False)
                    anomaly_type = server_response.get("anomaly_type", "None")
                    
                    # Log to console
                    if anomaly:
                        print(" ALERT: Patient: " + patient["name"] + " | Status: " + str(status) + " | Anomaly: " + str(anomaly_type))
                    
                except requests.exceptions.ConnectionError:
                    print("Connection Error: FastAPI backend (app.py) is not running. Retrying...")
                    break
                except Exception as e:
                    print("Error posting telemetry: " + str(e))
            
            tick += 1
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\nStopping Wearable Simulator cleanly.")
