// Weather data based on the March 2, 2026 intelligence report

export const weatherZones = [
    {
        id: 'us-ne-blizzard',
        name: 'US Northeast Blizzard',
        type: 'blizzard',
        severity: 4,
        description: 'Heavy snowfall and reduced visibility across the Northeast corridor',
        polygon: [
            [44, -76], [44, -70], [40, -70], [38, -74], [39, -76]
        ],
        affectedAirports: ['JFK'],
        windSpeed: 45,
        visibility: 0.5,
        active: true
    },
    {
        id: 'pac-nw-wind',
        name: 'Pacific Northwest Winds',
        type: 'wind',
        severity: 3,
        description: 'Strong gusting winds causing delays in Pacific Northwest',
        polygon: [
            [49, -125], [49, -121], [45, -121], [45, -125]
        ],
        affectedAirports: [],
        windSpeed: 55,
        visibility: 5,
        active: true
    },
    {
        id: 'arabian-dust',
        name: 'Arabian Peninsula Dust Storm',
        type: 'sandstorm',
        severity: 3,
        description: 'Dust storm reducing visibility across UAE and Oman',
        polygon: [
            [26, 52], [26, 57], [22, 58], [21, 54], [23, 52]
        ],
        affectedAirports: ['DXB', 'AUH', 'MCT'],
        windSpeed: 35,
        visibility: 2,
        active: true
    },
    {
        id: 'south-china-sea-storm',
        name: 'South China Sea Tropical Activity',
        type: 'storm',
        severity: 3,
        description: 'Tropical disturbance causing turbulence on Asia Pacific routes',
        polygon: [
            [18, 112], [20, 117], [15, 118], [12, 114]
        ],
        affectedAirports: ['SZX', 'CAN', 'HKG'],
        windSpeed: 40,
        visibility: 3,
        active: true
    }
];

export function getWeatherSeverityColor(severity) {
    if (severity >= 4) return '#ef4444';
    if (severity >= 3) return '#fbbf24';
    if (severity >= 2) return '#f97316';
    return '#34d399';
}

export function getWeatherTypeIcon(type) {
    const icons = {
        blizzard: '❄️',
        wind: '💨',
        storm: '⛈️',
        sandstorm: '🌪️',
        fog: '🌫️',
        thunderstorm: '⚡'
    };
    return icons[type] || '🌤️';
}
