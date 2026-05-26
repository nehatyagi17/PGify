// dashboard.js — Chart.js chart renderers for owner and admin dashboards

document.addEventListener('DOMContentLoaded', () => {
    // Determine which dashboard we're on and load accordingly
    const page = document.body.dataset.page;
    if (page === 'student-dashboard') loadStudentDashboard();
    if (page === 'owner-dashboard')   loadOwnerDashboard();
    if (page === 'admin-dashboard')   loadAdminDashboard();
});

/* ─── Chart.js global defaults ──────────────────────────────────────────── */
function getChartDefaults() {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    return {
        textColor:  isDark ? '#94A3B8' : '#64748B',
        gridColor:  isDark ? '#1E293B' : '#E2E8F0',
        bgColor:    isDark ? '#111827' : '#FFFFFF',
    };
}

/* ─── Student Dashboard ──────────────────────────────────────────────────── */
async function loadStudentDashboard() {
    const res = await apiCall('/api/student/dashboard');
    if (!res.success) return;

    const d = res.data;
    setInner('stat-booking',   d.booking_status === 'none' ? 'No booking' : capitalize(d.booking_status));
    setInner('stat-payments',  d.pending_payments);
    setInner('stat-complaints',d.open_complaints);
    setInner('stat-reviews',   d.reviews_given);

    // Load current booking card
    loadCurrentBooking();
    // Load recent payments
    loadRecentPayments();
}

async function loadCurrentBooking() {
    const res = await apiCall('/api/student/booking');
    const el = document.getElementById('current-booking-body');
    if (!el) return;

    if (!res.success || !res.data) {
        el.innerHTML = `<div class="empty-state">
            <div class="empty-icon">🏠</div>
            <h3>No Active Booking</h3>
            <p>Search for a PG and book a room to get started.</p>
            <a href="/student/search" class="btn btn-primary mt-2">Find a PG</a>
        </div>`;
        return;
    }
    const b = res.data;
    el.innerHTML = `
        <div class="booking-detail">
            <div class="booking-detail-item"><label>PG Name</label><span>${b.pg_name}</span></div>
            <div class="booking-detail-item"><label>Room</label><span>${b.room_number}</span></div>
            <div class="booking-detail-item"><label>Rent</label><span>₹${b.rent}/mo</span></div>
            <div class="booking-detail-item"><label>Move-in</label><span>${formatDate(b.move_in_date)}</span></div>
            <div class="booking-detail-item"><label>Status</label>
                <span class="badge badge-${b.status}">${b.status}</span></div>
        </div>`;
}

async function loadRecentPayments() {
    const res = await apiCall('/api/student/payments');
    const tbody = document.getElementById('payments-tbody');
    if (!tbody) return;

    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted">No payment records yet.</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.slice(0, 5).map(p => `
        <tr>
            <td>${monthName(p.month)} ${p.year}</td>
            <td>${p.pg_name || '—'}</td>
            <td>₹${p.amount.toLocaleString('en-IN')}</td>
            <td><span class="badge badge-${p.status}">${p.status}</span></td>
            <td>${p.receipt_number || '—'}</td>
        </tr>
    `).join('');
}

/* ─── Owner Dashboard ────────────────────────────────────────────────────── */
async function loadOwnerDashboard() {
    const res = await apiCall('/api/owner/dashboard');
    if (!res.success) return showToast('Failed to load dashboard', 'error');

    const d = res.data;
    setInner('stat-pgs',          d.total_pgs);
    setInner('stat-rooms',         d.total_rooms);
    setInner('stat-occupied',      d.occupied);
    setInner('stat-pending',       d.pending_bookings);
    setInner('stat-revenue',       formatINR(d.monthly_revenue));

    // Occupancy bar chart
    renderOccupancyChart(d.occupancy_chart);
    // Revenue line chart
    renderRevenueChart(d.revenue_chart);

    // Load booking requests table
    loadOwnerBookings();
}

function renderOccupancyChart(data) {
    const canvas = document.getElementById('occupancy-chart');
    if (!canvas) return;
    const { textColor, gridColor } = getChartDefaults();
    const labels = data.map(d => d.name);
    new Chart(canvas, {
        type: 'bar',
        data: {
            labels,
            datasets: [
                {
                    label: 'Occupied',
                    data: data.map(d => d.occupied),
                    backgroundColor: 'rgba(37,99,235,.75)',
                    borderRadius: 6,
                },
                {
                    label: 'Available',
                    data: data.map(d => Math.max(0, d.total - d.occupied)),
                    backgroundColor: 'rgba(34,197,94,.6)',
                    borderRadius: 6,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: textColor, font: { family: 'DM Sans' } } } },
            scales: {
                x: { stacked: true, ticks: { color: textColor }, grid: { color: gridColor } },
                y: { stacked: true, ticks: { color: textColor, stepSize: 1 }, grid: { color: gridColor } },
            },
        },
    });
}

function renderRevenueChart(data) {
    const canvas = document.getElementById('revenue-chart');
    if (!canvas) return;
    const { textColor, gridColor } = getChartDefaults();
    const labels = data.map(d => `${monthName(d.month)} ${d.year}`);
    new Chart(canvas, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Revenue (₹)',
                data: data.map(d => d.revenue),
                borderColor: '#2563EB',
                backgroundColor: 'rgba(37,99,235,.12)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#2563EB',
                pointRadius: 5,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: textColor, font: { family: 'DM Sans' } } } },
            scales: {
                x: { ticks: { color: textColor }, grid: { color: gridColor } },
                y: { ticks: { color: textColor, callback: v => '₹' + v.toLocaleString('en-IN') }, grid: { color: gridColor } },
            },
        },
    });
}

async function loadOwnerBookings() {
    const res = await apiCall('/api/owner/bookings');
    const tbody = document.getElementById('bookings-tbody');
    if (!tbody) return;

    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No booking requests.</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.filter(b => b.status === 'pending').slice(0, 10).map(b => `
        <tr>
            <td>${b.student_name}</td>
            <td>${b.pg_name}</td>
            <td>${b.room_number}</td>
            <td>₹${b.rent}/mo</td>
            <td>${formatDate(b.applied_at)}</td>
            <td><span class="badge badge-${b.status}">${b.status}</span></td>
            <td>
                <div class="action-btns">
                    <button class="btn btn-success btn-sm" onclick="handleBooking(${b.id},'approve')">✓</button>
                    <button class="btn btn-danger btn-sm"  onclick="handleBooking(${b.id},'reject')">✗</button>
                </div>
            </td>
        </tr>
    `).join('');
}

async function handleBooking(id, action) {
    const res = await apiCall(`/api/owner/bookings/${id}`, 'PUT', { action });
    if (res.success) {
        showToast(`Booking ${action}d!`, 'success');
        loadOwnerBookings();
        // Refresh stats
        loadOwnerDashboard();
    } else {
        showToast(res.message || 'Error', 'error');
    }
}

/* ─── Admin Dashboard ─────────────────────────────────────────────────────── */
async function loadAdminDashboard() {
    const res = await apiCall('/api/admin/dashboard');
    if (!res.success) return showToast('Failed to load dashboard', 'error');

    const d = res.data;
    setInner('stat-users',       d.total_users);
    setInner('stat-pgs',         d.total_pgs);
    setInner('stat-bookings',    d.total_bookings);
    setInner('stat-complaints',  d.open_complaints);

    renderUserGrowthChart(d.user_growth);
    renderComplaintsDonutChart(d.complaints_by_status);
    loadPendingApprovals();
}

function renderUserGrowthChart(data) {
    const canvas = document.getElementById('user-growth-chart');
    if (!canvas) return;
    const { textColor, gridColor } = getChartDefaults();
    const labels = data.map(d => `${monthName(d.month)} ${d.year}`);
    new Chart(canvas, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'New Users',
                data: data.map(d => d.count),
                borderColor: '#38BDF8',
                backgroundColor: 'rgba(56,189,248,.15)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#38BDF8',
                pointRadius: 5,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: textColor, font: { family: 'DM Sans' } } } },
            scales: {
                x: { ticks: { color: textColor }, grid: { color: gridColor } },
                y: { ticks: { color: textColor, stepSize: 1 }, grid: { color: gridColor } },
            },
        },
    });
}

function renderComplaintsDonutChart(data) {
    const canvas = document.getElementById('complaints-chart');
    if (!canvas) return;
    const { textColor } = getChartDefaults();
    const colorMap = { open: '#EF4444', in_progress: '#F59E0B', resolved: '#22C55E' };
    new Chart(canvas, {
        type: 'doughnut',
        data: {
            labels: data.map(d => capitalize(d.status.replace('_', ' '))),
            datasets: [{
                data: data.map(d => d.count),
                backgroundColor: data.map(d => colorMap[d.status] || '#64748B'),
                borderWidth: 0,
                hoverOffset: 8,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: { color: textColor, font: { family: 'DM Sans' }, padding: 16 },
                },
            },
            cutout: '68%',
        },
    });
}

async function loadPendingApprovals() {
    const res = await apiCall('/api/admin/pgs?approved=false');
    const tbody = document.getElementById('pending-pgs-tbody');
    if (!tbody) return;

    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No pending approvals. 🎉</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.map(pg => `
        <tr>
            <td>${pg.name}</td>
            <td>${pg.city}</td>
            <td>${pg.owner_name}</td>
            <td>₹${pg.rent_min}–₹${pg.rent_max}</td>
            <td><span class="badge badge-${pg.gender_allowed}">${pg.gender_allowed}</span></td>
            <td>
                <div class="approval-actions">
                    <button class="btn btn-success btn-sm" onclick="adminApprovePg(${pg.id})">Approve</button>
                    <button class="btn btn-danger btn-sm"  onclick="adminRejectPg(${pg.id})">Reject</button>
                </div>
            </td>
        </tr>
    `).join('');
}

async function adminApprovePg(id) {
    const res = await apiCall(`/api/admin/pgs/${id}/approve`, 'PUT');
    if (res.success) { showToast('PG approved!', 'success'); loadPendingApprovals(); loadAdminDashboard(); }
    else showToast(res.message, 'error');
}
async function adminRejectPg(id) {
    if (!confirm('Reject and remove this PG listing?')) return;
    const res = await apiCall(`/api/admin/pgs/${id}/reject`, 'PUT');
    if (res.success) { showToast('PG rejected.', 'info'); loadPendingApprovals(); }
    else showToast(res.message, 'error');
}

/* ─── Helpers ────────────────────────────────────────────────────────────── */
function setInner(id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
}
function capitalize(str) { return str ? str.charAt(0).toUpperCase() + str.slice(1) : ''; }
function monthName(n) {
    return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][n-1] || n;
}
