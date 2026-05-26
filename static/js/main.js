// main.js — Global utilities: theme, toast, sidebar, API helper, auth guard

document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    setupThemeToggle();
    setupSidebar();
    markActiveNav();
});

/* ─── Theme ──────────────────────────────────────────────────────────────── */
function initTheme() {
    const saved = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
    updateThemeIcon(saved);
}

function setupThemeToggle() {
    document.querySelectorAll('.theme-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            const current = document.documentElement.getAttribute('data-theme');
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            localStorage.setItem('theme', next);
            updateThemeIcon(next);
        });
    });
}

function updateThemeIcon(theme) {
    document.querySelectorAll('.theme-toggle').forEach(btn => {
        btn.textContent = theme === 'dark' ? '☀️' : '🌙';
        btn.title = theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
    });
}

/* ─── Sidebar (mobile) ───────────────────────────────────────────────────── */
function setupSidebar() {
    const hamburger = document.getElementById('hamburger');
    const sidebar   = document.getElementById('sidebar');
    const overlay   = document.getElementById('sidebar-overlay');
    if (!hamburger || !sidebar) return;

    hamburger.addEventListener('click', openSidebar);
    overlay?.addEventListener('click', closeSidebar);
}

function openSidebar() {
    document.getElementById('sidebar')?.classList.add('open');
    document.getElementById('sidebar-overlay')?.classList.add('active');
}

function closeSidebar() {
    document.getElementById('sidebar')?.classList.remove('open');
    document.getElementById('sidebar-overlay')?.classList.remove('active');
}

/* ─── Highlight active nav link ──────────────────────────────────────────── */
function markActiveNav() {
    const path = window.location.pathname;
    document.querySelectorAll('.sidebar-nav a').forEach(a => {
        if (a.getAttribute('href') === path) {
            a.classList.add('active');
        }
    });
}

/* ─── Toast Notifications ────────────────────────────────────────────────── */
function showToast(message, type = 'info', duration = 3500) {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }

    const icons = { success: '✅', error: '❌', info: 'ℹ️' };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span class="toast-icon">${icons[type] || 'ℹ️'}</span> ${message}`;
    container.appendChild(toast);

    // Trigger animation
    requestAnimationFrame(() => {
        requestAnimationFrame(() => toast.classList.add('show'));
    });

    setTimeout(() => {
        toast.classList.remove('show');
        toast.addEventListener('transitionend', () => toast.remove(), { once: true });
    }, duration);
}

/* ─── API Helper ─────────────────────────────────────────────────────────── */
async function apiCall(url, method = 'GET', data = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include', // send httpOnly JWT cookie
    };

    if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
        options.body = JSON.stringify(data);
    }

    try {
        const res = await fetch(url, options);
        const json = await res.json();
        return json;
    } catch (err) {
        console.error('API error:', err);
        return { success: false, message: 'Network error. Please try again.' };
    }
}

/* ─── Logout ─────────────────────────────────────────────────────────────── */
async function logout() {
    const result = await apiCall('/api/auth/logout', 'POST');
    if (result.success) {
        showToast('Logged out successfully', 'success');
        setTimeout(() => { window.location.href = '/login'; }, 800);
    } else {
        showToast('Logout failed', 'error');
    }
}

// Wire up any logout button
document.querySelectorAll('#logout-btn, .logout-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        e.preventDefault();
        logout();
    });
});

/* ─── Stars renderer ─────────────────────────────────────────────────────── */
function renderStars(rating, max = 5) {
    let html = '';
    for (let i = 1; i <= max; i++) {
        html += i <= Math.round(rating)
            ? '<span class="star" style="color:#f59e0b">★</span>'
            : '<span class="star" style="color:var(--border)">★</span>';
    }
    return html;
}

/* ─── Format currency ────────────────────────────────────────────────────── */
function formatINR(amount) {
    return '₹' + Number(amount).toLocaleString('en-IN');
}

/* ─── Format date ────────────────────────────────────────────────────────── */
function formatDate(dateStr) {
    if (!dateStr) return '—';
    const d = new Date(dateStr);
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

/* ─── Skeleton helpers ────────────────────────────────────────────────────── */
function showSkeletons(containerId, count = 4) {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = Array(count).fill('').map(() =>
        `<div class="skeleton skeleton-card"></div>`
    ).join('');
}

function clearSkeletons(containerId) {
    const el = document.getElementById(containerId);
    if (el) el.innerHTML = '';
}
