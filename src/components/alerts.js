// Toast alert system

let alertQueue = [];
let alertId = 0;

export function showAlert(type, title, message, duration = 6000) {
    const container = document.getElementById('alert-container');
    if (!container) return;

    const id = ++alertId;
    const toast = document.createElement('div');
    toast.className = `alert-toast ${type}`;
    toast.id = `alert-${id}`;
    toast.innerHTML = `
    <div style="flex:1">
      <div class="alert-title">${getIcon(type)} ${title}</div>
      <div class="alert-message">${message}</div>
    </div>
    <button class="alert-close" onclick="this.parentElement.remove()">×</button>
  `;

    container.appendChild(toast);

    // Auto-remove
    setTimeout(() => {
        const el = document.getElementById(`alert-${id}`);
        if (el) {
            el.style.opacity = '0';
            el.style.transform = 'translateX(100%)';
            el.style.transition = 'all 0.3s ease';
            setTimeout(() => el.remove(), 300);
        }
    }, duration);
}

function getIcon(type) {
    const icons = {
        critical: '🚨',
        warning: '⚠️',
        info: 'ℹ️'
    };
    return icons[type] || 'ℹ️';
}

// Pre-defined scenario alerts
export const scenarioAlerts = [
    { type: 'critical', title: 'DXB Operations Halted', message: 'All inbound flights must reroute to SHJ or AUH. 95% cancellation rate.', delay: 3000 },
    { type: 'critical', title: 'SZX Delays >180min', message: 'Shenzhen incoming delays exceeding 3 hours. Ground delay program active.', delay: 8000 },
    { type: 'warning', title: 'Gulf Sector Fuel Advisory', message: 'Controllers: Prioritize fuel-critical flights in Arabian Gulf sectors.', delay: 14000 },
    { type: 'warning', title: 'Middle East Rerouting', message: 'EU-Asia traffic vectoring north over Caspian to bypass TLV risks.', delay: 20000 },
    { type: 'info', title: 'BAH Disruption Index 4.6', message: 'Bahrain at 92% cancellation rate. Geopolitical tension advisory active.', delay: 26000 },
    { type: 'warning', title: 'A380 Hydraulic Monitor', message: 'Fleet-wide: Monitor A380s on long-haul for hydraulic drift. Risk score 12%.', delay: 32000 },
    { type: 'info', title: 'DXB Returnee Advisory', message: 'Schedule pre-flight diagnostics for all aircraft returning from DXB operations.', delay: 40000 },
];

export function startScenarioAlerts() {
    scenarioAlerts.forEach(alert => {
        setTimeout(() => {
            showAlert(alert.type, alert.title, alert.message);
        }, alert.delay);
    });
}
