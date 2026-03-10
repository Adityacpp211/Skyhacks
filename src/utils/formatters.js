// Formatting utilities

export function formatTime(date = new Date()) {
    return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
}

export function formatDate(date = new Date()) {
    return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

export function formatDateTime(date = new Date()) {
    return `${formatDate(date)} ${formatTime(date)}`;
}

export function formatNumber(num) {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
}

export function severityBadge(severity) {
    if (severity >= 4.5) return { class: 'red', label: 'Critical' };
    if (severity >= 3.5) return { class: 'orange', label: 'High' };
    if (severity >= 2.5) return { class: 'yellow', label: 'Moderate' };
    if (severity >= 1.5) return { class: 'purple', label: 'Low' };
    return { class: 'green', label: 'Minimal' };
}

export function statusBadge(status) {
    const map = {
        critical: { class: 'red', label: 'Critical' },
        severe: { class: 'orange', label: 'Severe' },
        elevated: { class: 'yellow', label: 'Elevated' },
        moderate: { class: 'purple', label: 'Moderate' },
        normal: { class: 'green', label: 'Normal' },
        enroute: { class: 'cyan', label: 'En Route' },
        landing: { class: 'yellow', label: 'Landing' },
        takeoff: { class: 'green', label: 'Takeoff' },
        holding: { class: 'orange', label: 'Holding' },
        diverted: { class: 'red', label: 'Diverted' },
        nominal: { class: 'green', label: 'Nominal' },
        monitor: { class: 'yellow', label: 'Monitor' },
        caution: { class: 'orange', label: 'Caution' },
    };
    return map[status] || { class: 'blue', label: status };
}

export function createBadgeHTML(status) {
    const b = statusBadge(status);
    return `<span class="badge ${b.class}">${b.label}</span>`;
}

export function healthColor(value) {
    if (value >= 90) return '#34d399';
    if (value >= 75) return '#fbbf24';
    if (value >= 60) return '#f97316';
    return '#ef4444';
}

export function priorityIcon(priority) {
    const icons = {
        high: '🔴',
        medium: '🟡',
        low: '🟢'
    };
    return icons[priority] || '⚪';
}
