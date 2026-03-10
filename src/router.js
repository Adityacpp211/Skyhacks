// Simple hash-based router

const routes = {};
let currentRoute = 'overview';
let navigationCallback = null;

export function registerRoute(name, renderFn) {
    routes[name] = renderFn;
}

export function onNavigate(callback) {
    navigationCallback = callback;
}

export function navigate(route, skipCallback = false) {
    if (routes[route]) {
        currentRoute = route;
        window.location.hash = route;
        const content = document.getElementById('content');
        if (content) {
            content.innerHTML = '';
            content.className = 'content animate-fade-in';
            routes[route](content);
        }
        if (!skipCallback && navigationCallback) {
            navigationCallback(route);
        }
    }
}

export function getCurrentRoute() {
    return currentRoute;
}

export function initRouter() {
    // Handle hash changes
    window.addEventListener('hashchange', () => {
        const hash = window.location.hash.slice(1) || 'overview';
        if (hash !== currentRoute) {
            navigate(hash);
        }
    });

    // Initial route
    const hash = window.location.hash.slice(1) || 'overview';
    currentRoute = hash;
}
