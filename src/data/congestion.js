// Congestion prediction data

export const sectors = [
    {
        id: 'arabian-gulf',
        name: 'Arabian Gulf',
        lat: 25.5, lng: 53,
        severity: 5.0,
        status: 'critical',
        currentLoad: 92,
        capacity: 100,
        description: 'DXB outage causing massive diversion traffic',
        forecast: [
            { time: 15, severity: 5.0, load: 95 },
            { time: 30, severity: 5.0, load: 93 },
            { time: 60, severity: 4.8, load: 88 },
            { time: 120, severity: 4.2, load: 78 }
        ],
        runwaySaturation: 98
    },
    {
        id: 'south-china-sea',
        name: 'South China Sea',
        lat: 18, lng: 114,
        severity: 4.5,
        status: 'severe',
        currentLoad: 85,
        capacity: 100,
        description: 'SZX/CAN congestion spilling into sea corridors',
        forecast: [
            { time: 15, severity: 4.5, load: 88 },
            { time: 30, severity: 4.6, load: 90 },
            { time: 60, severity: 4.2, load: 82 },
            { time: 120, severity: 3.5, load: 70 }
        ],
        runwaySaturation: 88
    },
    {
        id: 'arabian-sea',
        name: 'Arabian Sea',
        lat: 18, lng: 65,
        severity: 3.8,
        status: 'elevated',
        currentLoad: 72,
        capacity: 100,
        description: 'Diversion traffic from DXB routing through Indian Ocean',
        forecast: [
            { time: 15, severity: 3.8, load: 75 },
            { time: 30, severity: 4.0, load: 78 },
            { time: 60, severity: 3.5, load: 68 },
            { time: 120, severity: 3.0, load: 60 }
        ],
        runwaySaturation: 55
    },
    {
        id: 'east-med',
        name: 'Eastern Mediterranean',
        lat: 34, lng: 33,
        severity: 3.5,
        status: 'elevated',
        currentLoad: 68,
        capacity: 100,
        description: 'Geopolitical tensions causing rerouting from TLV',
        forecast: [
            { time: 15, severity: 3.5, load: 70 },
            { time: 30, severity: 3.6, load: 72 },
            { time: 60, severity: 3.3, load: 65 },
            { time: 120, severity: 2.8, load: 55 }
        ],
        runwaySaturation: 45
    },
    {
        id: 'west-india',
        name: 'Western India (BOM/DEL)',
        lat: 23, lng: 73,
        severity: 1.8,
        status: 'normal',
        currentLoad: 45,
        capacity: 100,
        description: 'Low current risk; watching for Middle East cascade',
        forecast: [
            { time: 15, severity: 1.8, load: 45 },
            { time: 30, severity: 1.9, load: 48 },
            { time: 60, severity: 2.2, load: 52 },
            { time: 120, severity: 2.8, load: 62 }
        ],
        runwaySaturation: 35
    },
    {
        id: 'north-atlantic',
        name: 'North Atlantic Track',
        lat: 50, lng: -30,
        severity: 1.5,
        status: 'normal',
        currentLoad: 42,
        capacity: 100,
        description: 'Normal operations, minor weather advisories',
        forecast: [
            { time: 15, severity: 1.5, load: 42 },
            { time: 30, severity: 1.6, load: 44 },
            { time: 60, severity: 1.5, load: 43 },
            { time: 120, severity: 1.4, load: 40 }
        ],
        runwaySaturation: 30
    },
    {
        id: 'east-asia',
        name: 'East Asia Approaches',
        lat: 28, lng: 120,
        severity: 3.2,
        status: 'moderate',
        currentLoad: 65,
        capacity: 100,
        description: 'Increased inbound traffic to SZX/CAN/HKG',
        forecast: [
            { time: 15, severity: 3.2, load: 68 },
            { time: 30, severity: 3.5, load: 72 },
            { time: 60, severity: 3.0, load: 62 },
            { time: 120, severity: 2.5, load: 52 }
        ],
        runwaySaturation: 60
    },
    {
        id: 'us-northeast',
        name: 'US Northeast Corridor',
        lat: 41, lng: -74,
        severity: 2.5,
        status: 'moderate',
        currentLoad: 55,
        capacity: 100,
        description: 'Blizzard causing ground delays at JFK/EWR',
        forecast: [
            { time: 15, severity: 2.5, load: 55 },
            { time: 30, severity: 2.8, load: 60 },
            { time: 60, severity: 2.5, load: 55 },
            { time: 120, severity: 2.0, load: 45 }
        ],
        runwaySaturation: 50
    }
];

export function getSeverityColor(severity) {
    if (severity >= 4.5) return '#ef4444';
    if (severity >= 3.5) return '#f97316';
    if (severity >= 2.5) return '#fbbf24';
    if (severity >= 1.5) return '#a78bfa';
    return '#34d399';
}

export function getSeverityLabel(severity) {
    if (severity >= 4.5) return 'Critical';
    if (severity >= 3.5) return 'High';
    if (severity >= 2.5) return 'Moderate';
    if (severity >= 1.5) return 'Low';
    return 'Minimal';
}

export function getHeatmapData() {
    return sectors.map(s => ({
        lat: s.lat,
        lng: s.lng,
        intensity: s.severity / 5,
        radius: 40 + s.currentLoad * 0.3
    }));
}
