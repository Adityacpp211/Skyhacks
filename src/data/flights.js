// Simulated flight data generator
import { airports } from './airports.js';

const airlines = [
    { code: 'EK', name: 'Emirates', icao: 'UAE' },
    { code: 'QR', name: 'Qatar Airways', icao: 'QTR' },
    { code: 'EY', name: 'Etihad', icao: 'ETD' },
    { code: 'AI', name: 'Air India', icao: 'AIC' },
    { code: '6E', name: 'IndiGo', icao: 'IGO' },
    { code: 'BA', name: 'British Airways', icao: 'BAW' },
    { code: 'LH', name: 'Lufthansa', icao: 'DLH' },
    { code: 'AF', name: 'Air France', icao: 'AFR' },
    { code: 'CX', name: 'Cathay Pacific', icao: 'CPA' },
    { code: 'SQ', name: 'Singapore Airlines', icao: 'SIA' },
    { code: 'AA', name: 'American Airlines', icao: 'AAL' },
    { code: 'UA', name: 'United Airlines', icao: 'UAL' },
    { code: 'CZ', name: 'China Southern', icao: 'CSN' },
    { code: 'CA', name: 'Air China', icao: 'CCA' },
    { code: 'TK', name: 'Turkish Airlines', icao: 'THY' },
    { code: 'NH', name: 'ANA', icao: 'ANA' },
    { code: 'KE', name: 'Korean Air', icao: 'KAL' },
    { code: 'QF', name: 'Qantas', icao: 'QFA' },
];

const aircraftTypes = [
    'B777-300ER', 'B787-9', 'A380-800', 'A350-900', 'B737-800',
    'A320neo', 'B747-8', 'A330-900', 'B767-300', 'A321XLR'
];

const flightStatuses = ['enroute', 'enroute', 'enroute', 'landing', 'takeoff', 'holding', 'diverted'];

function randomBetween(min, max) {
    return Math.random() * (max - min) + min;
}

function randomInt(min, max) {
    return Math.floor(randomBetween(min, max + 1));
}

function randomItem(arr) {
    return arr[Math.floor(Math.random() * arr.length)];
}

function generateCallsign(airline) {
    return `${airline.code}${randomInt(100, 999)}`;
}

function interpolatePosition(origin, dest, progress) {
    return {
        lat: origin.lat + (dest.lat - origin.lat) * progress,
        lng: origin.lng + (dest.lng - origin.lng) * progress
    };
}

function calculateHeading(from, to) {
    const dLng = (to.lng - from.lng) * Math.PI / 180;
    const lat1 = from.lat * Math.PI / 180;
    const lat2 = to.lat * Math.PI / 180;
    const y = Math.sin(dLng) * Math.cos(lat2);
    const x = Math.cos(lat1) * Math.sin(lat2) - Math.sin(lat1) * Math.cos(lat2) * Math.cos(dLng);
    let heading = Math.atan2(y, x) * 180 / Math.PI;
    return (heading + 360) % 360;
}

function generateFlight(id) {
    const airline = randomItem(airlines);
    const origin = randomItem(airports);
    let dest = randomItem(airports);
    while (dest.code === origin.code) dest = randomItem(airports);

    const progress = randomBetween(0.05, 0.95);
    const pos = interpolatePosition(origin, dest, progress);
    const heading = calculateHeading(origin, dest);

    let status = randomItem(flightStatuses);
    // flights near DXB should be holding
    if (dest.code === 'DXB' && progress > 0.7) status = 'holding';
    if (origin.code === 'DXB' && progress < 0.1) status = 'diverted';

    const altitude = status === 'landing' ? randomInt(2000, 10000)
        : status === 'takeoff' ? randomInt(1000, 8000)
            : status === 'holding' ? randomInt(8000, 15000)
                : randomInt(28000, 42000);

    const speed = status === 'landing' ? randomInt(140, 200)
        : status === 'takeoff' ? randomInt(150, 250)
            : status === 'holding' ? randomInt(200, 280)
                : randomInt(420, 560);

    return {
        id,
        callsign: generateCallsign(airline),
        airline: airline.name,
        airlineCode: airline.code,
        aircraft: randomItem(aircraftTypes),
        origin: origin.code,
        originName: origin.name,
        destination: dest.code,
        destName: dest.name,
        lat: pos.lat + randomBetween(-0.5, 0.5),
        lng: pos.lng + randomBetween(-0.5, 0.5),
        altitude,
        speed,
        heading: heading + randomBetween(-5, 5),
        status,
        progress,
        squawk: status === 'holding' ? '7600' : String(randomInt(1000, 7777)),
        fuelRemaining: randomInt(20, 95),
        eta: `${randomInt(0, 8)}h ${randomInt(0, 59)}m`,
    };
}

let flights = [];

export function initFlights(count = 85) {
    flights = [];
    for (let i = 0; i < count; i++) {
        flights.push(generateFlight(i));
    }
    return flights;
}

export function getFlights() {
    return flights;
}

export function updateFlightPositions() {
    flights.forEach(f => {
        if (f.status === 'enroute') {
            const origin = airports.find(a => a.code === f.origin);
            const dest = airports.find(a => a.code === f.destination);
            if (origin && dest) {
                f.progress = Math.min(f.progress + randomBetween(0.001, 0.004), 0.99);
                const newPos = interpolatePosition(origin, dest, f.progress);
                f.lat = newPos.lat;
                f.lng = newPos.lng;
                f.heading = calculateHeading(origin, dest);
            }
        } else if (f.status === 'holding') {
            f.lat += randomBetween(-0.02, 0.02);
            f.lng += randomBetween(-0.02, 0.02);
            f.heading = (f.heading + randomBetween(5, 15)) % 360;
        }
        // Small speed/altitude jitter
        f.speed += randomInt(-5, 5);
        f.altitude += randomInt(-100, 100);
    });
    return flights;
}

export function getFlightStats() {
    const total = flights.length;
    const enroute = flights.filter(f => f.status === 'enroute').length;
    const landing = flights.filter(f => f.status === 'landing').length;
    const holding = flights.filter(f => f.status === 'holding').length;
    const diverted = flights.filter(f => f.status === 'diverted').length;
    return { total, enroute, landing, holding, diverted };
}
