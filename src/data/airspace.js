// Airspace restriction and advisory data

export const restrictedZones = [
    {
        id: 'me-conflict-1',
        name: 'Middle East Conflict Zone Alpha',
        type: 'conflict',
        severity: 5,
        description: 'Active geopolitical tensions — avoid overfly',
        polygon: [
            [34, 33], [34, 37], [30, 37], [29, 35], [31, 33]
        ],
        active: true,
        advisory: 'Reroute all traffic via Turkish or Egyptian FIRs'
    },
    {
        id: 'me-conflict-2',
        name: 'Arabian Gulf Restricted',
        type: 'restricted',
        severity: 4,
        description: 'Military operations — restricted altitude bands FL300-FL400',
        polygon: [
            [28, 48], [28, 55], [24, 56], [23, 51], [25, 48]
        ],
        active: true,
        advisory: 'Request alternate routing via Pakistan FIR or Oman'
    },
    {
        id: 'dxb-tmz',
        name: 'DXB Terminal Maneuvering Zone',
        type: 'temporary',
        severity: 5,
        description: 'DXB operations halted — holding patterns in effect',
        polygon: [
            [26, 54.5], [26, 56.2], [24.5, 56.2], [24.5, 54.5]
        ],
        active: true,
        advisory: 'DXB inbounds rerouted to SHJ/AUH — expect 200+ min delays'
    }
];

export const notams = [
    {
        id: 'NOTAM-2026-0302-001',
        airport: 'DXB',
        title: 'Airport Operations Suspended',
        severity: 'critical',
        issued: '2026-03-02T18:00Z',
        expires: '2026-03-03T06:00Z',
        description: 'All arrivals and departures suspended due to infrastructure outage. 95% cancellation rate, divert to SHJ or AUH.',
        active: true
    },
    {
        id: 'NOTAM-2026-0302-002',
        airport: 'BAH',
        title: 'Reduced Operations — Bahrain',
        severity: 'critical',
        issued: '2026-03-02T16:30Z',
        expires: '2026-03-03T04:00Z',
        description: 'Disruption index 4.6 — 92% cancellation rate due to regional geopolitical tensions.',
        active: true
    },
    {
        id: 'NOTAM-2026-0302-003',
        airport: 'TLV',
        title: 'Elevated Security — Ben Gurion',
        severity: 'warning',
        issued: '2026-03-02T14:00Z',
        expires: '2026-03-03T14:00Z',
        description: 'Enhanced security screening. Expect 60-90 min additional delays on all departures.',
        active: true
    },
    {
        id: 'NOTAM-2026-0302-004',
        airport: 'SZX',
        title: 'Congestion Advisory — Shenzhen',
        severity: 'warning',
        issued: '2026-03-02T20:00Z',
        expires: '2026-03-03T08:00Z',
        description: 'Delays exceeding 180 minutes on inbound traffic. Ground delay program active.',
        active: true
    },
    {
        id: 'NOTAM-2026-0302-005',
        airport: 'JFK',
        title: 'Winter Weather Advisory',
        severity: 'info',
        issued: '2026-03-02T12:00Z',
        expires: '2026-03-03T00:00Z',
        description: 'Blizzard conditions expected. De-icing required for all departures. Reduced arrival rate.',
        active: true
    },
    {
        id: 'NOTAM-2026-0302-006',
        airport: 'AUH',
        title: 'Temporary Diversion Hub',
        severity: 'info',
        issued: '2026-03-02T19:00Z',
        expires: '2026-03-03T06:00Z',
        description: 'AUH accepting DXB diversions. Increased traffic — expect minor delays.',
        active: true
    }
];

export function getZoneTypeColor(type) {
    const colors = {
        conflict: 'rgba(239, 68, 68, 0.2)',
        restricted: 'rgba(249, 115, 22, 0.2)',
        temporary: 'rgba(251, 191, 36, 0.2)',
        military: 'rgba(167, 139, 250, 0.2)'
    };
    return colors[type] || 'rgba(99, 130, 255, 0.15)';
}

export function getZoneBorderColor(type) {
    const colors = {
        conflict: '#ef4444',
        restricted: '#f97316',
        temporary: '#fbbf24',
        military: '#a78bfa'
    };
    return colors[type] || '#6382ff';
}
