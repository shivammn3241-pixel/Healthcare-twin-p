// Global Application State
let activePatientUuid = null;
let pollingInterval = null;
let cardioChart = null;
let respChart = null;
let lastIngestedTimestamp = null;
let sessionAlerts = []; // Keep track of alerts in current session

// Color variables matching our premium CSS theme
const COLORS = {
    primary: '#10b981',
    secondary: '#8b5cf6',
    warning: '#f59e0b',
    danger: '#ef4444',
    info: '#3b82f6',
    chartGrid: 'rgba(255, 255, 255, 0.05)',
    chartText: '#94a3b8'
};

// Initialize Application
document.addEventListener("DOMContentLoaded", () => {
    initCharts();
    loadPatients();
    
    // Clear alerts button handler
    document.getElementById("clear-alerts").addEventListener("click", () => {
        sessionAlerts = [];
        updateAlertsTable();
    });
});

// Load Patient List from API
async function loadPatients() {
    try {
        const response = await fetch("/api/v1/patients");
        if (!response.ok) throw new Error("Failed to load patients");
        
        const patients = await response.json();
        const listContainer = document.getElementById("patient-list");
        listContainer.innerHTML = "";
        
        if (patients.length === 0) {
            listContainer.innerHTML = `<li class="no-patients">No patients registered</li>`;
            return;
        }
        
        patients.forEach((patient, index) => {
            const li = document.createElement("li");
            li.className = `patient-item ${index === 0 ? 'active' : ''}`;
            li.dataset.uuid = patient.uuid;
            
            // Get initials for avatar
            const initials = patient.name.split(" ").map(n => n[0]).join("").substring(0, 2).toUpperCase();
            
            li.innerHTML = `
                <div class="patient-item-avatar">${initials}</div>
                <div class="patient-item-details">
                    <span class="patient-item-name">${patient.name}</span>
                    <span class="patient-item-meta">Age: ${patient.age} | ${patient.biological_sex}</span>
                </div>
                <div class="patient-item-status-dot status-dot-normal" id="status-dot-${patient.uuid}"></div>
            `;
            
            li.addEventListener("click", () => selectPatient(patient.uuid));
            listContainer.appendChild(li);
        });
        
        // Select first patient by default
        if (patients.length > 0) {
            selectPatient(patients[0].uuid);
        }
        
    } catch (error) {
        console.error("Error loading patients:", error);
        document.getElementById("patient-list").innerHTML = `
            <li class="error-item" style="color: var(--color-danger); padding: 12px; font-size: 0.8rem;">
                <i class="fa-solid fa-triangle-exclamation"></i> Error loading registry.
            </li>
        `;
    }
}

// Select a Patient
function selectPatient(uuid) {
    if (activePatientUuid === uuid) return;
    
    activePatientUuid = uuid;
    
    // Update active class in sidebar list
    const items = document.querySelectorAll(".patient-item");
    items.forEach(item => {
        if (item.dataset.uuid === uuid) {
            item.classList.add("active");
        } else {
            item.classList.remove("active");
        }
    });
    
    // Reset state for new patient
    lastIngestedTimestamp = null;
    sessionAlerts = [];
    updateAlertsTable();
    
    // Reset charts
    resetCharts();
    
    // Perform initial load and start polling
    if (pollingInterval) clearInterval(pollingInterval);
    
    loadPatientHistory(uuid).then(() => {
        fetchPatientTwin(); // Fetch immediately
        pollingInterval = setInterval(fetchPatientTwin, 2000); // Poll every 2 seconds
    });
}

// Fetch Patient Twin Data
async function fetchPatientTwin() {
    if (!activePatientUuid) return;
    
    try {
        const response = await fetch(`/api/v1/patients/${activePatientUuid}/twin`);
        if (!response.ok) throw new Error("Failed to fetch digital twin");
        
        const twin = await response.json();
        updateDashboardUI(twin);
        
    } catch (error) {
        console.error("Error fetching patient digital twin:", error);
        document.getElementById("stream-status-text").textContent = "API Error";
        document.getElementById("stream-pulse").className = "stream-pulse pulse-searching";
    }
}

// Load Historical Data to pre-populate charts
async function loadPatientHistory(uuid) {
    try {
        const response = await fetch(`/api/v1/patients/${uuid}/history?limit=30`);
        if (!response.ok) throw new Error("Failed to load patient history");
        
        const history = await response.json();
        
        if (history && history.length > 0) {
            const labels = [];
            const hrs = [];
            const sbps = [];
            const dbps = [];
            const spo2s = [];
            const temps = [];
            
            history.forEach(point => {
                const timeStr = formatTimestamp(point.timestamp);
                labels.push(timeStr);
                hrs.push(point.heart_rate_bpm);
                sbps.push(point.systolic_bp);
                dbps.push(point.diastolic_bp);
                spo2s.push(point.blood_oxygen_spo2);
                temps.push(point.skin_temp_celsius);
                
                // If historical records have anomalies, add to list (only once)
                if (point.anomaly_flag && point.anomaly_type) {
                    addAlert(point.timestamp, point.anomaly_type, point.heart_rate_bpm, point.blood_oxygen_spo2);
                }
            });
            
            // Populate charts
            cardioChart.data.labels = labels;
            cardioChart.data.datasets[0].data = hrs;
            cardioChart.data.datasets[1].data = sbps;
            cardioChart.data.datasets[2].data = dbps;
            cardioChart.update();
            
            respChart.data.labels = labels;
            respChart.data.datasets[0].data = spo2s;
            respChart.data.datasets[1].data = temps;
            respChart.update();
            
            lastIngestedTimestamp = history[history.length - 1].timestamp;
        }
    } catch (error) {
        console.error("Error loading history:", error);
    }
}

// Update the entire UI with new digital twin metrics
function updateDashboardUI(twin) {
    const patient = twin.patient;
    const latest = twin.latest_telemetry;
    const risks = twin.risk_scores;
    const forecast = twin.forecast;
    
    // 1. Patient Header Info
    document.getElementById("patient-name").textContent = patient.name;
    document.getElementById("patient-age").textContent = patient.age;
    document.getElementById("patient-sex").textContent = patient.biological_sex;
    document.getElementById("patient-uuid").textContent = patient.uuid;
    document.getElementById("patient-profile-type").textContent = patient.risk_profile;
    
    // Set initials in big avatar
    const initials = patient.name.split(" ").map(n => n[0]).join("").substring(0, 2).toUpperCase();
    const avatar = document.getElementById("header-patient-avatar");
    avatar.textContent = initials;
    
    // Color code the avatar based on risk profile
    if (patient.risk_profile === "Athlete") {
        avatar.style.background = `linear-gradient(135deg, var(--color-secondary), #6d28d9)`;
    } else if (patient.risk_profile === "Cardiovascular Risk") {
        avatar.style.background = `linear-gradient(135deg, var(--color-warning), #b45309)`;
    } else {
        avatar.style.background = `linear-gradient(135deg, var(--color-primary), #047857)`;
    }
    
    if (!latest) {
        // No data streams yet
        setStreamStatus("searching", "Awaiting Telemetry Stream");
        resetMetricFields();
        return;
    }
    
    // Check connection age: if data was received in last 6 seconds, stream is active
    const dataTime = new Date(latest.timestamp);
    const now = new Date();
    const ageSeconds = (now - dataTime) / 1000;
    
    if (ageSeconds < 10) {
        if (latest.anomaly_flag) {
            setStreamStatus("anomaly", "Physiological Alert Ingestion");
            // Set status dot in sidebar to red
            updateSidebarStatusDot(patient.uuid, "danger");
        } else {
            setStreamStatus("active", "Live Stream Active");
            // Set status dot in sidebar to green
            updateSidebarStatusDot(patient.uuid, "normal");
        }
    } else {
        setStreamStatus("searching", "Device Off-line (Last sync: " + formatTimestamp(latest.timestamp) + ")");
        updateSidebarStatusDot(patient.uuid, "warning");
    }
    
    // 2. Update Risk Radial Rings & Values
    updateRadialGauge("health-index-ring", "health-index-value", risks.health_index);
    updateRadialGauge("cv-stress-ring", "cv-stress-value", risks.cardiovascular_stress);
    updateRadialGauge("hypoxia-risk-ring", "hypoxia-risk-value", risks.hypoxia_risk);
    updateRadialGauge("fatigue-score-ring", "fatigue-score-value", risks.fatigue_score);
    
    // 3. Update Metric Display Cards
    updateMetricCard("hr", latest.heart_rate_bpm, latest.activity_mode);
    updateMetricCard("spo2", latest.blood_oxygen_spo2);
    updateMetricCard("bp", `${latest.systolic_bp}/${latest.diastolic_bp}`, {sbp: latest.systolic_bp, dbp: latest.diastolic_bp});
    updateMetricCard("temp", latest.skin_temp_celsius);
    
    // 4. Update Charts with new real-time tick
    if (latest.timestamp !== lastIngestedTimestamp) {
        const timeLabel = formatTimestamp(latest.timestamp);
        
        // Add to Cardio Chart
        addChartData(cardioChart, timeLabel, [latest.heart_rate_bpm, latest.systolic_bp, latest.diastolic_bp]);
        
        // Add to Resp & Temp Chart
        addChartData(respChart, timeLabel, [latest.blood_oxygen_spo2, latest.skin_temp_celsius]);
        
        lastIngestedTimestamp = latest.timestamp;
        
        // 5. Handle Real-Time Anomaly Alerts Feed
        if (latest.anomaly_flag && latest.anomaly_type) {
            addAlert(latest.timestamp, latest.anomaly_type, latest.heart_rate_bpm, latest.blood_oxygen_spo2);
        }
    }
    
    // 6. Update AI Trends & Recommendations
    document.getElementById("ai-forecast-text").textContent = forecast.forecast_text;
    document.getElementById("pred-hr").textContent = forecast.predictions ? `${forecast.predictions.heart_rate_4h} BPM` : "--";
    document.getElementById("pred-spo2").textContent = forecast.predictions ? `${forecast.predictions.spo2_4h}%` : "--";
    document.getElementById("pred-health").textContent = forecast.predictions ? `${forecast.predictions.health_index_4h}%` : "--";
    
    const recsList = document.getElementById("recs-list");
    recsList.innerHTML = "";
    forecast.recommendations.forEach(rec => {
        const li = document.createElement("li");
        li.textContent = rec;
        recsList.appendChild(li);
    });
}

// Format ISO string to HH:MM:SS
function formatTimestamp(isoStr) {
    try {
        const date = new Date(isoStr);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
    } catch (e) {
        return "--:--:--";
    }
}

// Update Stream Status Bar
function setStreamStatus(state, text) {
    const pulse = document.getElementById("stream-pulse");
    const statusText = document.getElementById("stream-status-text");
    
    statusText.textContent = text;
    
    if (state === "active") {
        pulse.className = "stream-pulse pulse-active";
    } else if (state === "anomaly") {
        pulse.className = "stream-pulse pulse-anomaly";
    } else {
        pulse.className = "stream-pulse pulse-searching";
    }
}

// Update Sidebar Patient dot status
function updateSidebarStatusDot(uuid, status) {
    const dot = document.getElementById(`status-dot-${uuid}`);
    if (dot) {
        dot.className = `patient-item-status-dot status-dot-${status}`;
    }
}

// Reset metric fields when no data
function resetMetricFields() {
    document.getElementById("val-hr").textContent = "--";
    document.getElementById("val-spo2").textContent = "--";
    document.getElementById("val-bp").textContent = "--/--";
    document.getElementById("val-temp").textContent = "--";
    
    document.getElementById("bar-hr").style.width = "0%";
    document.getElementById("bar-spo2").style.width = "0%";
    document.getElementById("bar-bp").style.width = "0%";
    document.getElementById("bar-temp").style.width = "0%";
}

// Update Radial Progress Ring Gauge
function updateRadialGauge(ringId, valueId, score) {
    const valueText = document.getElementById(valueId);
    valueText.textContent = `${score}%`;
    
    const ring = document.getElementById(ringId);
    if (!ring) return;
    
    const r = parseFloat(ring.getAttribute("r"));
    const circumference = 2 * Math.PI * r;
    const offset = circumference - (score / 100) * circumference;
    
    ring.style.strokeDasharray = circumference;
    ring.style.strokeDashoffset = offset;
}

// Update Individual Metric Display Card
function updateMetricCard(type, value, extra = null) {
    const numSpan = document.getElementById(`val-${type}`);
    const bar = document.getElementById(`bar-${type}`);
    const card = document.getElementById(`card-${type}`);
    const trendSpan = document.getElementById(`trend-${type}`);
    
    numSpan.textContent = value;
    
    let percentage = 0;
    let isAbnormal = false;
    let isCritical = false;
    
    if (type === "hr") {
        const hr = parseFloat(value);
        percentage = Math.min(100, (hr / 180) * 100);
        bar.style.width = `${percentage}%`;
        
        const activity = extra; // In this case, extra holds activity mode
        if (activity === "sedentary") {
            if (hr > 100 || hr < 45) {
                isCritical = hr > 115 || hr < 40;
                isAbnormal = true;
            }
        } else {
            if (hr > 170 || hr < 55) {
                isCritical = hr > 185 || hr < 50;
                isAbnormal = true;
            }
        }
        
        // Dynamic trend icon
        setTrendLabel(trendSpan, hr, 72, "BPM");
        
    } else if (type === "spo2") {
        const spo2 = parseFloat(value);
        percentage = Math.min(100, Math.max(0, ((spo2 - 80) / 20) * 100)); // Map 80-100% range
        bar.style.width = `${percentage}%`;
        
        if (spo2 < 95.0) {
            isCritical = spo2 < 93.0;
            isAbnormal = true;
        }
        
        setTrendLabel(trendSpan, spo2, 98.5, "%");
        
    } else if (type === "bp") {
        const sbp = extra.sbp;
        const dbp = extra.dbp;
        percentage = Math.min(100, ((sbp - 80) / 120) * 100);
        bar.style.width = `${percentage}%`;
        
        if (sbp > 140 || dbp > 90 || sbp < 90 || dbp < 60) {
            isCritical = sbp > 175 || dbp > 115;
            isAbnormal = true;
        }
        
        setTrendLabel(trendSpan, sbp, 120, "sys");
        
    } else if (type === "temp") {
        const temp = parseFloat(value);
        percentage = Math.min(100, Math.max(0, ((temp - 34) / 8) * 100)); // Map 34-42C
        bar.style.width = `${percentage}%`;
        
        if (temp > 37.8 || temp < 35.3) {
            isCritical = temp > 38.5 || temp < 35.0;
            isAbnormal = true;
        }
        
        setTrendLabel(trendSpan, temp, 36.6, "C");
    }
    
    // Apply styling classes to metric card
    if (isCritical) {
        card.className = "card metric-card metric-alert-danger";
    } else if (isAbnormal) {
        card.className = "card metric-card metric-alert-warning";
    } else {
        card.className = "card metric-card";
    }
}

// Format trend text on top of card
function setTrendLabel(span, currentVal, normalVal, suffix) {
    const diff = currentVal - normalVal;
    if (Math.abs(diff) < (normalVal * 0.05)) { // within 5%
        span.className = "metric-trend text-neutral";
        span.innerHTML = `<i class="fa-solid fa-minus"></i> Stable`;
    } else if (diff > 0) {
        span.className = "metric-trend text-rising";
        span.innerHTML = `<i class="fa-solid fa-arrow-trend-up"></i> Elevated`;
    } else {
        span.className = "metric-trend text-falling";
        span.innerHTML = `<i class="fa-solid fa-arrow-trend-down"></i> Depressed`;
    }
}

// Log clinical alerts in memory and redraw UI log table
function addAlert(timestamp, description, hr, spo2) {
    // Check if duplicate alert in last 4 seconds
    const isDuplicate = sessionAlerts.some(a => {
        const tDiff = Math.abs(new Date(a.timestamp) - new Date(timestamp)) / 1000;
        return tDiff < 4 && a.description === description;
    });
    
    if (isDuplicate) return;
    
    const severity = (description.includes("Crisis") || description.includes("Hypoxia") || hr > 140 || spo2 < 92) ? "Critical" : "Warning";
    
    const alert = {
        timestamp: timestamp,
        description: description,
        severity: severity,
        metrics: `HR: ${hr} | O2: ${spo2}%`
    };
    
    sessionAlerts.unshift(alert); // Add to beginning of array
    
    // Limit log size to 25 items
    if (sessionAlerts.length > 25) {
        sessionAlerts.pop();
    }
    
    updateAlertsTable();
}

// Render active alerts list
function updateAlertsTable() {
    const tbody = document.getElementById("alerts-log");
    tbody.innerHTML = "";
    
    if (sessionAlerts.length === 0) {
        tbody.innerHTML = `
            <tr class="no-alerts">
                <td colspan="4">No critical alerts logged for this digital twin.</td>
            </tr>
        `;
        return;
    }
    
    sessionAlerts.forEach(alert => {
        const tr = document.createElement("tr");
        tr.className = "alert-item-row";
        
        const time = formatTimestamp(alert.timestamp);
        const badgeClass = alert.severity === "Critical" ? "alert-badge-danger" : "alert-badge-warning";
        
        tr.innerHTML = `
            <td>${time}</td>
            <td>${alert.metrics}</td>
            <td><span class="alert-badge-table ${badgeClass}">${alert.severity}</span></td>
            <td style="font-weight: 500; color: var(--text-primary);">${alert.description}</td>
        `;
        tbody.appendChild(tr);
    });
}

// Instantiate Chart.js objects
function initCharts() {
    // Set default chart font colors
    Chart.defaults.color = COLORS.chartText;
    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.font.size = 10;
    
    // Cardio Chart
    const ctxCardio = document.getElementById('cardioChart').getContext('2d');
    cardioChart = new Chart(ctxCardio, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Heart Rate (BPM)',
                    data: [],
                    borderColor: COLORS.danger,
                    backgroundColor: 'rgba(239, 68, 68, 0.05)',
                    borderWidth: 2,
                    tension: 0.45,
                    pointRadius: 1,
                    yAxisID: 'y'
                },
                {
                    label: 'Systolic BP (mmHg)',
                    data: [],
                    borderColor: '#a855f7',
                    borderWidth: 1.5,
                    tension: 0.4,
                    pointRadius: 0,
                    yAxisID: 'yBP'
                },
                {
                    label: 'Diastolic BP (mmHg)',
                    data: [],
                    borderColor: '#c084fc',
                    borderWidth: 1.5,
                    borderDash: [3, 3],
                    tension: 0.4,
                    pointRadius: 0,
                    yAxisID: 'yBP'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    position: 'top',
                    labels: { boxWidth: 10, padding: 8 }
                }
            },
            scales: {
                x: {
                    grid: { color: COLORS.chartGrid, drawBorder: false },
                    ticks: { maxTicksLimit: 6 }
                },
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    min: 40,
                    max: 180,
                    grid: { color: COLORS.chartGrid, drawBorder: false },
                    title: { display: true, text: 'HR (BPM)', color: COLORS.danger }
                },
                yBP: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    min: 50,
                    max: 200,
                    grid: { drawOnChartArea: false }, // avoid grid overlapping
                    title: { display: true, text: 'BP (mmHg)', color: '#a855f7' }
                }
            }
        }
    });

    // Respiratory & Temperature Chart
    const ctxResp = document.getElementById('respChart').getContext('2d');
    respChart = new Chart(ctxResp, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Blood Oxygen (%)',
                    data: [],
                    borderColor: COLORS.info,
                    backgroundColor: 'rgba(59, 130, 246, 0.08)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.35,
                    pointRadius: 1,
                    yAxisID: 'yO2'
                },
                {
                    label: 'Skin Temp (C)',
                    data: [],
                    borderColor: COLORS.warning,
                    borderWidth: 1.5,
                    tension: 0.4,
                    pointRadius: 0,
                    yAxisID: 'yTemp'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    position: 'top',
                    labels: { boxWidth: 10, padding: 8 }
                }
            },
            scales: {
                x: {
                    grid: { color: COLORS.chartGrid, drawBorder: false },
                    ticks: { maxTicksLimit: 6 }
                },
                yO2: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    min: 80,
                    max: 100,
                    grid: { color: COLORS.chartGrid, drawBorder: false },
                    title: { display: true, text: 'O2 (%)', color: COLORS.info }
                },
                yTemp: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    min: 34,
                    max: 41,
                    grid: { drawOnChartArea: false },
                    title: { display: true, text: 'Temp (C)', color: COLORS.warning }
                }
            }
        }
    });
}

// Append new point to charts, scrolling the graph after 30 points
function addChartData(chart, label, dataArray) {
    chart.data.labels.push(label);
    
    // Add data to each dataset
    chart.data.datasets.forEach((dataset, idx) => {
        dataset.data.push(dataArray[idx]);
    });
    
    // Keep a maximum of 30 historical points to scroll nicely
    if (chart.data.labels.length > 30) {
        chart.data.labels.shift();
        chart.data.datasets.forEach(dataset => {
            dataset.data.shift();
        });
    }
    
    chart.update('none'); // Update without animation for performance in real-time plotting
}

// Reset charts data
function resetCharts() {
    if (!cardioChart || !respChart) return;
    
    cardioChart.data.labels = [];
    cardioChart.data.datasets.forEach(d => d.data = []);
    cardioChart.update();
    
    respChart.data.labels = [];
    respChart.data.datasets.forEach(d => d.data = []);
    respChart.update();
}
