// Chart.js dark-theme configuration helpers
import { Chart, registerables } from 'chart.js';
Chart.register(...registerables);

export const darkTheme = {
    color: '#8b95b0',
    borderColor: 'rgba(99, 130, 255, 0.1)',
    backgroundColor: 'rgba(99, 130, 255, 0.05)',
};

// Set global defaults
Chart.defaults.color = darkTheme.color;
Chart.defaults.borderColor = darkTheme.borderColor;
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 11;
Chart.defaults.plugins.legend.labels.usePointStyle = true;
Chart.defaults.plugins.legend.labels.pointStyleWidth = 10;
Chart.defaults.animation.duration = 800;
Chart.defaults.animation.easing = 'easeOutQuart';

export function createLineChart(ctx, labels, datasets, options = {}) {
    return new Chart(ctx, {
        type: 'line',
        data: { labels, datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: { position: 'top' },
                tooltip: {
                    backgroundColor: '#151c2e',
                    borderColor: 'rgba(99, 130, 255, 0.3)',
                    borderWidth: 1,
                    titleFont: { weight: '600' },
                    padding: 10,
                    cornerRadius: 8
                }
            },
            scales: {
                x: { grid: { color: 'rgba(99, 130, 255, 0.06)' } },
                y: { grid: { color: 'rgba(99, 130, 255, 0.06)' }, beginAtZero: true }
            },
            ...options
        }
    });
}

export function createBarChart(ctx, labels, datasets, options = {}) {
    return new Chart(ctx, {
        type: 'bar',
        data: { labels, datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#151c2e',
                    borderColor: 'rgba(99, 130, 255, 0.3)',
                    borderWidth: 1,
                    padding: 10,
                    cornerRadius: 8
                }
            },
            scales: {
                x: { grid: { display: false } },
                y: { grid: { color: 'rgba(99, 130, 255, 0.06)' }, beginAtZero: true }
            },
            ...options
        }
    });
}

export function createDoughnutChart(ctx, labels, data, colors) {
    return new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels,
            datasets: [{
                data,
                backgroundColor: colors,
                borderColor: '#151c2e',
                borderWidth: 3,
                hoverOffset: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '70%',
            plugins: {
                legend: { position: 'bottom', labels: { padding: 15 } },
                tooltip: {
                    backgroundColor: '#151c2e',
                    borderColor: 'rgba(99, 130, 255, 0.3)',
                    borderWidth: 1,
                    padding: 10,
                    cornerRadius: 8
                }
            }
        }
    });
}

export function getGradient(ctx, colorStart, colorEnd) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, colorStart);
    gradient.addColorStop(1, colorEnd);
    return gradient;
}
