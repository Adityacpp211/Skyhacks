// Aircraft health telemetry simulation

const aircraftFleet = [
    { reg: 'A6-EUA', type: 'A380-800', airline: 'Emirates', age: 8, totalHours: 42000, lastMaintenance: '2026-02-15' },
    { reg: 'A6-EVC', type: 'B777-300ER', airline: 'Emirates', age: 5, totalHours: 28000, lastMaintenance: '2026-02-20' },
    { reg: 'A7-BCA', type: 'B787-9', airline: 'Qatar Airways', age: 3, totalHours: 18000, lastMaintenance: '2026-02-25' },
    { reg: 'A6-BLA', type: 'B787-9', airline: 'Etihad', age: 4, totalHours: 22000, lastMaintenance: '2026-02-18' },
    { reg: 'VT-ANK', type: 'B787-9', airline: 'Air India', age: 6, totalHours: 32000, lastMaintenance: '2026-02-22' },
    { reg: 'VT-ITE', type: 'A320neo', airline: 'IndiGo', age: 2, totalHours: 12000, lastMaintenance: '2026-02-28' },
    { reg: 'G-XWBA', type: 'A350-900', airline: 'British Airways', age: 3, totalHours: 16000, lastMaintenance: '2026-02-24' },
    { reg: 'D-AIXA', type: 'A350-900', airline: 'Lufthansa', age: 4, totalHours: 20000, lastMaintenance: '2026-02-19' },
    { reg: 'B-HNP', type: 'B777-300ER', airline: 'Cathay Pacific', age: 7, totalHours: 38000, lastMaintenance: '2026-02-14' },
    { reg: '9V-SMA', type: 'A350-900', airline: 'Singapore Airlines', age: 2, totalHours: 11000, lastMaintenance: '2026-03-01' },
    { reg: 'N783AN', type: 'B777-300ER', airline: 'American Airlines', age: 9, totalHours: 45000, lastMaintenance: '2026-02-10' },
    { reg: 'TC-JJL', type: 'B777-300ER', airline: 'Turkish Airlines', age: 6, totalHours: 33000, lastMaintenance: '2026-02-17' },
    { reg: 'JA891A', type: 'B787-9', airline: 'ANA', age: 3, totalHours: 15000, lastMaintenance: '2026-02-26' },
    { reg: 'HL7614', type: 'A380-800', airline: 'Korean Air', age: 10, totalHours: 52000, lastMaintenance: '2026-02-12' },
    { reg: 'VH-OQA', type: 'A380-800', airline: 'Qantas', age: 11, totalHours: 55000, lastMaintenance: '2026-02-08' },
];

function randomBetween(min, max) {
    return Math.random() * (max - min) + min;
}

function generateHealthData(aircraft) {
    const isOld = aircraft.age > 7;
    const isHighHours = aircraft.totalHours > 40000;
    const isA380onLongHaul = aircraft.type === 'A380-800';
    const isDxbRoute = aircraft.airline === 'Emirates' || aircraft.airline === 'Etihad';

    const baseRisk = isOld ? 15 : isHighHours ? 12 : 5;
    const heatStress = isDxbRoute ? 8 : 0;

    return {
        ...aircraft,
        engine: {
            temp: Math.round(randomBetween(850, isOld ? 1050 : 980)),
            vibration: Math.round(randomBetween(0.2, isOld ? 1.8 : 0.9) * 100) / 100,
            oilPressure: Math.round(randomBetween(isOld ? 38 : 42, 55)),
            n1Speed: Math.round(randomBetween(88, 96) * 10) / 10,
            health: Math.round(randomBetween(isOld ? 72 : 85, 99)),
            status: isOld ? 'monitor' : 'nominal'
        },
        hydraulics: {
            pressure: Math.round(randomBetween(isA380onLongHaul ? 2800 : 2950, 3100)),
            fluidLevel: Math.round(randomBetween(isA380onLongHaul ? 82 : 90, 100)),
            health: Math.round(randomBetween(isA380onLongHaul ? 78 : 88, 99)),
            driftDetected: isA380onLongHaul && Math.random() > 0.6,
            status: isA380onLongHaul ? 'caution' : 'nominal'
        },
        electrical: {
            voltage: Math.round(randomBetween(112, 118) * 10) / 10,
            loadPercent: Math.round(randomBetween(45, 82)),
            batteryCharge: Math.round(randomBetween(75, 100)),
            health: Math.round(randomBetween(88, 99)),
            status: 'nominal'
        },
        avionics: {
            gpsAccuracy: Math.round(randomBetween(1, 5) * 10) / 10,
            commStatus: 'operational',
            autopilotReliability: Math.round(randomBetween(95, 99.9) * 10) / 10,
            health: Math.round(randomBetween(90, 99)),
            status: 'nominal'
        },
        overallHealth: Math.round(randomBetween(isOld ? 75 : 85, 98)),
        riskScore: Math.min(Math.round(baseRisk + heatStress + randomBetween(-3, 5)), 100),
        nextScheduledMaintenance: `${Math.round(randomBetween(50, 500))} flight hours`,
        predictedIssues: generatePredictedIssues(aircraft, isOld, isA380onLongHaul, isDxbRoute),
        recommendedActions: generateRecommendedActions(aircraft, isOld, isA380onLongHaul, isDxbRoute)
    };
}

function generatePredictedIssues(aircraft, isOld, isA380, isDxb) {
    const issues = [];
    if (isOld) {
        issues.push({ system: 'Engine', issue: 'Increased turbine blade wear', probability: Math.round(randomBetween(15, 35)), timeframe: '500-1000 hrs' });
    }
    if (isA380) {
        issues.push({ system: 'Hydraulics', issue: 'Hydraulic drift in landing gear actuator', probability: 12, timeframe: '24-72 hrs' });
    }
    if (isDxb) {
        issues.push({ system: 'Engine', issue: 'Heat stress on GE9X components post-DXB ops', probability: Math.round(randomBetween(10, 20)), timeframe: '200-500 hrs' });
    }
    if (aircraft.totalHours > 30000) {
        issues.push({ system: 'Avionics', issue: 'FMS software update required', probability: 8, timeframe: 'Next check' });
    }
    return issues;
}

function generateRecommendedActions(aircraft, isOld, isA380, isDxb) {
    const actions = [];
    if (isDxb) {
        actions.push({ priority: 'high', action: 'Schedule pre-flight diagnostics for DXB returnees', system: 'Engine' });
    }
    if (isA380) {
        actions.push({ priority: 'medium', action: 'Monitor hydraulic drift on long-haul rotations', system: 'Hydraulics' });
    }
    if (isOld) {
        actions.push({ priority: 'medium', action: 'Expedite borescope inspection cycle', system: 'Engine' });
    }
    actions.push({ priority: 'low', action: 'Standard scheduled maintenance within parameters', system: 'General' });
    return actions;
}

let healthData = [];

export function initHealthData() {
    healthData = aircraftFleet.map(a => generateHealthData(a));
    return healthData;
}

export function getHealthData() {
    return healthData;
}

export function updateHealthData() {
    healthData = healthData.map(a => {
        // Small jitter updates
        a.engine.temp += Math.round(randomBetween(-5, 5));
        a.engine.vibration = Math.round((a.engine.vibration + randomBetween(-0.05, 0.05)) * 100) / 100;
        a.hydraulics.pressure += Math.round(randomBetween(-10, 10));
        a.electrical.loadPercent += Math.round(randomBetween(-2, 2));
        return a;
    });
    return healthData;
}

export function getFleetHealthSummary() {
    const total = healthData.length;
    const healthy = healthData.filter(a => a.overallHealth >= 90).length;
    const caution = healthData.filter(a => a.overallHealth >= 75 && a.overallHealth < 90).length;
    const warning = healthData.filter(a => a.overallHealth < 75).length;
    const avgHealth = Math.round(healthData.reduce((s, a) => s + a.overallHealth, 0) / total);
    return { total, healthy, caution, warning, avgHealth };
}
