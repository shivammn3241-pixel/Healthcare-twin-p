from typing import List, Dict, Any, Tuple
import math

def detect_anomalies(telemetry: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Performs multi-parametric real-time anomaly detection on incoming wearable data.
    Returns (anomaly_flag, anomaly_description)
    """
    hr = telemetry.get("heart_rate_bpm", 72.0)
    spo2 = telemetry.get("blood_oxygen_spo2", 98.5)
    temp = telemetry.get("skin_temp_celsius", 36.6)
    sbp = telemetry.get("systolic_bp", 120.0)
    dbp = telemetry.get("diastolic_bp", 80.0)
    rr = telemetry.get("respiration_rate", 16.0)
    activity = telemetry.get("activity_mode", "sedentary")

    anomalies = []

    # Tachycardia and Bradycardia (Activity-adjusted)
    if activity == "sedentary":
        if hr > 100:
            anomalies.append(f"Tachycardia ({hr} BPM in sedentary state)")
        elif hr < 45:
            anomalies.append(f"Bradycardia ({hr} BPM)")
    else: # Active
        if hr > 175:
            anomalies.append(f"Exertional Tachycardia ({hr} BPM)")
        elif hr < 60:
            anomalies.append(f"Abnormal Exertional Bradycardia ({hr} BPM)")

    # Hypoxia
    if spo2 < 94.0:
        anomalies.append(f"Hypoxia (SpO2 {spo2}%)")

    # Hyperthermia / Hypothermia
    if temp > 38.0:
        anomalies.append(f"Fever/Hyperthermia ({temp}C)")
    elif temp < 35.0:
        anomalies.append(f"Hypothermia ({temp}C)")

    # Hypertensive Crisis / Hypotension
    if sbp > 180 or dbp > 120:
        anomalies.append(f"Hypertensive Crisis ({int(sbp)}/{int(dbp)} mmHg)")
    elif sbp < 90 or dbp < 60:
        anomalies.append(f"Hypotension ({int(sbp)}/{int(dbp)} mmHg)")

    # Respiration Rate
    if rr > 26:
        anomalies.append(f"Tachypnea ({rr} breaths/min)")
    elif rr < 8:
        anomalies.append(f"Bradypnea ({rr} breaths/min)")

    if anomalies:
        return True, "; ".join(anomalies)
    return False, ""

def calculate_risk_scores(telemetry: Dict[str, Any]) -> Dict[str, float]:
    """
    Computes system-specific risk scores (0-100%) based on clinical heuristics.
    """
    hr = telemetry.get("heart_rate_bpm", 72.0)
    spo2 = telemetry.get("blood_oxygen_spo2", 98.5)
    temp = telemetry.get("skin_temp_celsius", 36.6)
    sbp = telemetry.get("systolic_bp", 120.0)
    dbp = telemetry.get("diastolic_bp", 80.0)
    rr = telemetry.get("respiration_rate", 16.0)
    activity = telemetry.get("activity_mode", "sedentary")

    # 1. Cardiovascular Stress (0 - 100%)
    hr_ref = 70.0
    if activity == "active":
        hr_ref = 110.0
    hr_dev = max(0.0, hr - hr_ref)
    hr_factor = min(1.0, hr_dev / 80.0) * 50.0 # 50% max weight
    
    bp_sys_dev = max(0.0, sbp - 120.0)
    bp_dia_dev = max(0.0, dbp - 80.0)
    bp_factor = min(1.0, (bp_sys_dev / 60.0) * 0.6 + (bp_dia_dev / 40.0) * 0.4) * 50.0 # 50% max weight
    
    cv_stress = round(hr_factor + bp_factor, 1)

    # 2. Hypoxia / Respiratory Risk (0 - 100%)
    spo2_dev = max(0.0, 99.0 - spo2)
    spo2_factor = min(1.0, spo2_dev / 10.0) * 80.0 # 80% max weight
    
    rr_dev = max(0.0, abs(rr - 16.0))
    rr_factor = min(1.0, rr_dev / 10.0) * 20.0 # 20% max weight
    
    hypoxia_risk = round(spo2_factor + rr_factor, 1)

    # 3. Metabolic & Fatigue Score (0 - 100%)
    # Rises with core temp elevation, extreme heart rate, and high activity time.
    temp_dev = max(0.0, abs(temp - 36.6))
    temp_factor = min(1.0, temp_dev / 2.0) * 40.0 # 40% max weight
    
    fatigue_hr_factor = min(1.0, abs(hr - 72.0) / 100.0) * 30.0 # 30% max weight
    
    act_factor = 30.0 if activity == "active" else 10.0 # Active mode increases metabolic load
    
    fatigue_score = round(temp_factor + fatigue_hr_factor + act_factor, 1)

    # 4. Overall Health Index (0 - 100%)
    # Perfect is 100. Decreases as risks elevate.
    health_index = 100.0 - (cv_stress * 0.4 + hypoxia_risk * 0.4 + fatigue_score * 0.2)
    health_index = max(0.0, min(100.0, round(health_index, 1)))

    return {
        "cardiovascular_stress": cv_stress,
        "hypoxia_risk": hypoxia_risk,
        "fatigue_score": fatigue_score,
        "health_index": health_index
    }

def forecast_trends_and_recommend(history: List[Dict[str, Any]], current_telemetry: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fits simple linear models to the recent historical data (up to 15 mins) to project
    biometrics for the next 4 hours and generate personalized medicine suggestions.
    """
    if len(history) < 5:
        # Not enough history yet to compute a stable slope, provide static recommendations
        return {
            "forecast_text": "AI Model is gathering physiological history... Trend forecast will stabilize in 30 seconds.",
            "predictions": {
                "heart_rate_4h": current_telemetry.get("heart_rate_bpm"),
                "spo2_4h": current_telemetry.get("blood_oxygen_spo2"),
                "health_index_4h": calculate_risk_scores(current_telemetry)["health_index"]
            },
            "recommendations": generate_static_recommendations(current_telemetry)
        }

    # Extract historical fields
    hrs = [r["heart_rate_bpm"] for r in history]
    spo2s = [r["blood_oxygen_spo2"] for r in history]
    sbps = [r["systolic_bp"] for r in history]
    
    # Calculate simple slopes (change per step, assuming steps are regular)
    n = len(history)
    x = list(range(n))
    
    def calculate_slope(y_vals: list) -> float:
        # Simple linear regression slope
        x_mean = sum(x) / n
        y_mean = sum(y_vals) / n
        num = sum((x[i] - x_mean) * (y_vals[i] - y_mean) for i in range(n))
        den = sum((x[i] - x_mean) ** 2 for i in range(n))
        return num / den if den != 0 else 0.0

    hr_slope = calculate_slope(hrs)
    spo2_slope = calculate_slope(spo2s)
    sbp_slope = calculate_slope(sbps)

    # Project values 4 hours (simulated as 100 ticks ahead)
    # Slow down trends so they don't explode to infinity/zero
    projected_hr = max(40.0, min(200.0, round(current_telemetry["heart_rate_bpm"] + (hr_slope * 20), 1)))
    projected_spo2 = max(80.0, min(100.0, round(current_telemetry["blood_oxygen_spo2"] + (spo2_slope * 10), 1)))
    projected_sbp = max(80.0, min(220.0, round(current_telemetry["systolic_bp"] + (sbp_slope * 15), 1)))

    # Compute a forecasted health index
    projected_telemetry = {
        "heart_rate_bpm": projected_hr,
        "blood_oxygen_spo2": projected_spo2,
        "systolic_bp": projected_sbp,
        "diastolic_bp": current_telemetry.get("diastolic_bp", 80.0),
        "skin_temp_celsius": current_telemetry.get("skin_temp_celsius", 36.6),
        "respiration_rate": current_telemetry.get("respiration_rate", 16.0),
        "activity_mode": current_telemetry.get("activity_mode", "sedentary")
    }
    projected_health = calculate_risk_scores(projected_telemetry)["health_index"]

    # Build forecast explanation text
    trends = []
    if abs(hr_slope) > 0.1:
        trends.append(f"heart rate is {'rising' if hr_slope > 0 else 'falling'} ({'+' if hr_slope > 0 else ''}{round(hr_slope, 2)} BPM/min)")
    if abs(spo2_slope) > 0.05:
        trends.append(f"oxygen saturation is {'rising' if spo2_slope > 0 else 'dropping'} ({'+' if spo2_slope > 0 else ''}{round(spo2_slope, 3)}%/min)")
    if abs(sbp_slope) > 0.1:
        trends.append(f"blood pressure is {'trending up' if sbp_slope > 0 else 'trending down'}")

    if trends:
        trend_summary = ", and ".join(trends)
        forecast_text = f"AI Analysis of the last {n * 2}s indicates {trend_summary}. "
        
        if projected_health < calculate_risk_scores(current_telemetry)["health_index"] - 5:
            forecast_text += f"If current trajectory persists, digital twin health index is projected to decline to {projected_health}% in 4h. Preventive action recommended."
        elif projected_health > calculate_risk_scores(current_telemetry)["health_index"] + 5:
            forecast_text += f"Recovery trend detected. Health index is projected to improve to {projected_health}% in 4h."
        else:
            forecast_text += "Physiological state remains stable; no major health drops forecasted in the next 4 hours."
    else:
        forecast_text = "Steady physiological state. AI predicts stable biometrics and a healthy digital twin index (approx. {}%) for the next 4 hours.".format(projected_health)

    # Combine static and dynamic slope-based recommendations
    recommendations = generate_static_recommendations(current_telemetry)
    
    # Dynamic trend recommendations
    if hr_slope > 0.3 and current_telemetry["activity_mode"] == "sedentary":
        recommendations.insert(0, "🚨 Heart rate is rising rapidly while resting. Engage in slow, paced deep breathing and sit in an upright position.")
    if spo2_slope < -0.1:
        recommendations.insert(0, "🚨 Oxygen levels are on a downward trend. Avoid physical strain and check respiratory rate. Adjust posture.")

    return {
        "forecast_text": forecast_text,
        "predictions": {
            "heart_rate_4h": projected_hr,
            "spo2_4h": projected_spo2,
            "health_index_4h": projected_health
        },
        "recommendations": recommendations[:4] # Keep top 4 most critical recommendations
    }

def generate_static_recommendations(telemetry: Dict[str, Any]) -> List[str]:
    hr = telemetry.get("heart_rate_bpm", 72.0)
    spo2 = telemetry.get("blood_oxygen_spo2", 98.5)
    temp = telemetry.get("skin_temp_celsius", 36.6)
    sbp = telemetry.get("systolic_bp", 120.0)
    dbp = telemetry.get("diastolic_bp", 80.0)
    rr = telemetry.get("respiration_rate", 16.0)
    activity = telemetry.get("activity_mode", "sedentary")

    recs = []

    # SpO2 recommendations
    if spo2 < 93.0:
        recs.append("Critical: Administer supplemental oxygen if available and seek immediate clinical attention.")
    elif spo2 < 95.0:
        recs.append("Oxygen levels low: Sit upright, open a window for fresh air, and practice pursed-lip breathing.")

    # Blood pressure recommendations
    if sbp > 160 or dbp > 100:
        recs.append("Hypertension: Sit quietly, minimize sensory stimulation, and verify if daily blood pressure medication was taken.")
    elif sbp < 95:
        recs.append("Hypotension: Drink a glass of water, consume a small salty snack, and avoid standing up too quickly.")

    # Heart rate recommendations
    if hr > 100 and activity == "sedentary":
        recs.append("Elevated resting HR: Perform vagal maneuvers (e.g., coughing, cold water splash to face) and rest.")
    elif hr < 45 and activity == "sedentary":
        recs.append("Bradycardia: Assess for lightheadedness or fatigue. Avoid sudden changes in posture.")

    # Skin temperature recommendations
    if temp > 38.0:
        recs.append("Hyperthermia: Remain hydrated (electrolyte fluids), rest in a cool room, and apply a cold compress.")
    elif temp < 35.2:
        recs.append("Hypothermia: Dress in warm layers, consume warm fluids, and stay active if safe to do so.")

    # Default general precision medicine guidance if everything is normal
    if not recs:
        recs.append("Optimal health state: Maintain your current hydration levels. Aim for 30 minutes of aerobic exercise today.")
        recs.append("Sleep hygiene: Ensure 7-8 hours of sleep tonight to support autonomic recovery and HRV.")
        recs.append("Dietary recommendation: Balance sodium and potassium intake. Target 2L of water intake.")

    return recs
