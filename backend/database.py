import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "healthcare_twin.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Patients Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        uuid TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        biological_sex TEXT NOT NULL,
        risk_profile TEXT NOT NULL
    )
    """)
    
    # Create Telemetry Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_uuid TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        heart_rate_bpm REAL NOT NULL,
        blood_oxygen_spo2 REAL NOT NULL,
        skin_temp_celsius REAL NOT NULL,
        systolic_bp REAL NOT NULL,
        diastolic_bp REAL NOT NULL,
        respiration_rate REAL NOT NULL,
        activity_mode TEXT NOT NULL,
        anomaly_flag INTEGER NOT NULL,
        anomaly_type TEXT,
        FOREIGN KEY (patient_uuid) REFERENCES patients (uuid)
    )
    """)
    
    conn.commit()
    
    # Seed default patients if they don't exist
    cursor.execute("SELECT COUNT(*) FROM patients")
    if cursor.fetchone()[0] == 0:
        default_patients = [
            ("e3b0c442-98fc-11ee-b9d1-0242ac120002", "Sammith", 28, "Male", "Athlete"),
            ("a9d4c281-a67b-4df2-a398-4c919d381014", "Balali", 67, "Female", "Cardiovascular Risk"),
            ("b8c47f9a-1c88-444a-9d7a-cfb3d2bfa03e", "Ashish", 41, "Male", "Healthy Control")
        ]
        cursor.executemany(
            "INSERT INTO patients (uuid, name, age, biological_sex, risk_profile) VALUES (?, ?, ?, ?, ?)",
            default_patients
        )
        conn.commit()
        print("Seeded database with default patients.")
        
    conn.close()

def get_patients():
    conn = get_db_connection()
    patients = conn.execute("SELECT * FROM patients").fetchall()
    conn.close()
    return [dict(p) for p in patients]

def get_patient(uuid):
    conn = get_db_connection()
    patient = conn.execute("SELECT * FROM patients WHERE uuid = ?", (uuid,)).fetchone()
    conn.close()
    return dict(patient) if patient else None

def insert_telemetry(patient_uuid, timestamp, heart_rate, spo2, skin_temp, systolic_bp, diastolic_bp, respiration_rate, activity_mode, anomaly_flag, anomaly_type=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO telemetry (
            patient_uuid, timestamp, heart_rate_bpm, blood_oxygen_spo2, skin_temp_celsius, 
            systolic_bp, diastolic_bp, respiration_rate, activity_mode, anomaly_flag, anomaly_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        patient_uuid, timestamp, heart_rate, spo2, skin_temp, 
        systolic_bp, diastolic_bp, respiration_rate, activity_mode, 
        1 if anomaly_flag else 0, anomaly_type
    ))
    conn.commit()
    conn.close()

def get_telemetry_history(patient_uuid, limit=100):
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT * FROM telemetry 
        WHERE patient_uuid = ? 
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (patient_uuid, limit)).fetchall()
    conn.close()
    # Return chronologically (oldest first)
    return [dict(r) for r in reversed(rows)]

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
