// Sidebar navigation component

const navItems = [
    { id: 'overview', icon: '📊', label: 'Overview', section: 'main' },
    { id: 'air-traffic', icon: '✈️', label: 'Air Traffic', badge: null, section: 'monitoring' },
    { id: 'airspace', icon: '🛡️', label: 'Airspace Intel', section: 'monitoring' },
    { id: 'congestion', icon: '🔥', label: 'Congestion', badge: '3', section: 'prediction' },
    { id: 'trajectory', icon: '🧭', label: 'Trajectory', section: 'prediction' },
    { id: 'health', icon: '🔧', label: 'Aircraft Health', section: 'maintenance' },
    { id: 'decisions', icon: '📋', label: 'Decision Support', badge: '5', section: 'support' },
];

const sectionLabels = {
    main: 'Dashboard',
    monitoring: 'Monitoring',
    prediction: 'Prediction',
    maintenance: 'Maintenance',
    support: 'Support'
};

export function renderSidebar(container, activeRoute, onNavigate) {
    let currentSection = '';
    let navHTML = '';

    navItems.forEach(item => {
        if (item.section !== currentSection) {
            currentSection = item.section;
            navHTML += `<div class="sidebar-section-label">${sectionLabels[currentSection]}</div>`;
        }
        const isActive = activeRoute === item.id;
        const badgeHTML = item.badge ? `<span class="nav-badge">${item.badge}</span>` : '';
        navHTML += `
      <div class="nav-item ${isActive ? 'active' : ''}" data-route="${item.id}">
        <span class="nav-icon">${item.icon}</span>
        <span>${item.label}</span>
        ${badgeHTML}
      </div>
    `;
    });

    container.innerHTML = `
    <div class="sidebar-logo">
      <div class="logo-icon">✈</div>
      <div class="logo-text">
        <h1>SkyPulse AI</h1>
        <span>Aviation Intelligence</span>
      </div>
    </div>
    <nav class="sidebar-nav">
      ${navHTML}
    </nav>
    <div class="sidebar-status">
      <div class="status-indicator">
        <span class="status-dot"></span>
        <span>System Online · Live Feed</span>
      </div>
    </div>
  `;

    // Attach click handlers
    container.querySelectorAll('.nav-item').forEach(el => {
        el.addEventListener('click', () => {
            const route = el.dataset.route;
            onNavigate(route);
        });
    });
}
