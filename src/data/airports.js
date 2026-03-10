// Major airports database with real-world coordinates and simulated status data
export const airports = [
  { code: 'DXB', name: 'Dubai International', city: 'Dubai', country: 'UAE', lat: 25.2532, lng: 55.3657, runways: 2, capacity: 90, status: 'critical', cancellations: 95, avgDelay: 200, flights: 12, disruption: 5.0 },
  { code: 'SZX', name: 'Shenzhen Bao\'an', city: 'Shenzhen', country: 'China', lat: 22.6393, lng: 113.8107, runways: 2, capacity: 65, status: 'severe', cancellations: 45, avgDelay: 180, flights: 34, disruption: 4.8 },
  { code: 'CAN', name: 'Guangzhou Baiyun', city: 'Guangzhou', country: 'China', lat: 23.3924, lng: 113.2988, runways: 3, capacity: 78, status: 'severe', cancellations: 38, avgDelay: 150, flights: 42, disruption: 4.5 },
  { code: 'BOM', name: 'Chhatrapati Shivaji', city: 'Mumbai', country: 'India', lat: 19.0896, lng: 72.8656, runways: 2, capacity: 48, status: 'normal', cancellations: 5, avgDelay: 25, flights: 55, disruption: 1.8 },
  { code: 'DEL', name: 'Indira Gandhi Intl', city: 'Delhi', country: 'India', lat: 28.5562, lng: 77.1000, runways: 3, capacity: 72, status: 'normal', cancellations: 3, avgDelay: 18, flights: 68, disruption: 1.5 },
  { code: 'TLV', name: 'Ben Gurion', city: 'Tel Aviv', country: 'Israel', lat: 32.0114, lng: 34.8867, runways: 3, capacity: 38, status: 'elevated', cancellations: 30, avgDelay: 90, flights: 15, disruption: 3.8 },
  { code: 'AUH', name: 'Abu Dhabi Intl', city: 'Abu Dhabi', country: 'UAE', lat: 24.4330, lng: 54.6511, runways: 2, capacity: 45, status: 'elevated', cancellations: 25, avgDelay: 75, flights: 20, disruption: 3.5 },
  { code: 'BAH', name: 'Bahrain Intl', city: 'Manama', country: 'Bahrain', lat: 26.2708, lng: 50.6336, runways: 1, capacity: 22, status: 'critical', cancellations: 92, avgDelay: 195, flights: 5, disruption: 4.6 },
  { code: 'DOH', name: 'Hamad Intl', city: 'Doha', country: 'Qatar', lat: 25.2731, lng: 51.6081, runways: 2, capacity: 58, status: 'elevated', cancellations: 20, avgDelay: 65, flights: 28, disruption: 3.2 },
  { code: 'MCT', name: 'Muscat Intl', city: 'Muscat', country: 'Oman', lat: 23.5933, lng: 58.2844, runways: 1, capacity: 18, status: 'normal', cancellations: 2, avgDelay: 12, flights: 14, disruption: 1.2 },
  { code: 'LHR', name: 'Heathrow', city: 'London', country: 'UK', lat: 51.4700, lng: -0.4543, runways: 2, capacity: 85, status: 'normal', cancellations: 4, avgDelay: 22, flights: 72, disruption: 1.6 },
  { code: 'CDG', name: 'Charles de Gaulle', city: 'Paris', country: 'France', lat: 49.0097, lng: 2.5479, runways: 4, capacity: 82, status: 'normal', cancellations: 3, avgDelay: 15, flights: 65, disruption: 1.3 },
  { code: 'FRA', name: 'Frankfurt', city: 'Frankfurt', country: 'Germany', lat: 50.0379, lng: 8.5622, runways: 4, capacity: 80, status: 'normal', cancellations: 2, avgDelay: 12, flights: 58, disruption: 1.1 },
  { code: 'JFK', name: 'John F Kennedy', city: 'New York', country: 'USA', lat: 40.6413, lng: -73.7781, runways: 4, capacity: 80, status: 'moderate', cancellations: 12, avgDelay: 45, flights: 60, disruption: 2.5 },
  { code: 'SIN', name: 'Changi', city: 'Singapore', country: 'Singapore', lat: 1.3644, lng: 103.9915, runways: 2, capacity: 68, status: 'normal', cancellations: 1, avgDelay: 8, flights: 50, disruption: 0.8 },
  { code: 'HKG', name: 'Hong Kong Intl', city: 'Hong Kong', country: 'China', lat: 22.3080, lng: 113.9185, runways: 2, capacity: 70, status: 'moderate', cancellations: 10, avgDelay: 35, flights: 48, disruption: 2.2 },
  { code: 'NRT', name: 'Narita', city: 'Tokyo', country: 'Japan', lat: 35.7720, lng: 140.3929, runways: 2, capacity: 55, status: 'normal', cancellations: 2, avgDelay: 10, flights: 42, disruption: 1.0 },
  { code: 'ICN', name: 'Incheon', city: 'Seoul', country: 'South Korea', lat: 37.4602, lng: 126.4407, runways: 3, capacity: 72, status: 'normal', cancellations: 3, avgDelay: 14, flights: 55, disruption: 1.2 },
  { code: 'SYD', name: 'Sydney Kingsford', city: 'Sydney', country: 'Australia', lat: -33.9461, lng: 151.1772, runways: 3, capacity: 55, status: 'normal', cancellations: 1, avgDelay: 9, flights: 38, disruption: 0.9 },
  { code: 'LAX', name: 'Los Angeles Intl', city: 'Los Angeles', country: 'USA', lat: 33.9425, lng: -118.4081, runways: 4, capacity: 88, status: 'normal', cancellations: 5, avgDelay: 20, flights: 70, disruption: 1.7 },
  { code: 'ORD', name: "O'Hare", city: 'Chicago', country: 'USA', lat: 41.9742, lng: -87.9073, runways: 7, capacity: 92, status: 'moderate', cancellations: 15, avgDelay: 55, flights: 78, disruption: 2.8 },
  { code: 'IST', name: 'Istanbul Airport', city: 'Istanbul', country: 'Turkey', lat: 41.2753, lng: 28.7519, runways: 3, capacity: 75, status: 'normal', cancellations: 4, avgDelay: 18, flights: 62, disruption: 1.4 },
  { code: 'KUL', name: 'Kuala Lumpur Intl', city: 'Kuala Lumpur', country: 'Malaysia', lat: 2.7456, lng: 101.7099, runways: 2, capacity: 52, status: 'normal', cancellations: 2, avgDelay: 11, flights: 35, disruption: 1.0 },
  { code: 'BKK', name: 'Suvarnabhumi', city: 'Bangkok', country: 'Thailand', lat: 13.6900, lng: 100.7501, runways: 2, capacity: 60, status: 'normal', cancellations: 3, avgDelay: 14, flights: 45, disruption: 1.3 },
];

export function getAirportByCode(code) {
  return airports.find(a => a.code === code);
}

export function getStatusColor(status) {
  const colors = {
    critical: '#ef4444',
    severe: '#f97316',
    elevated: '#fbbf24',
    moderate: '#a78bfa',
    normal: '#34d399'
  };
  return colors[status] || '#8b95b0';
}

export function getStatusLabel(status) {
  const labels = {
    critical: 'Critical',
    severe: 'Severe',
    elevated: 'Elevated',
    moderate: 'Moderate',
    normal: 'Normal'
  };
  return labels[status] || 'Unknown';
}
