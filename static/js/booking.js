// booking.js — Booking workflow and complaint/review submission for student pages

document.addEventListener('DOMContentLoaded', () => {
    // Complaints page
    loadComplaints();
    setupComplaintForm();

    // Profile page
    loadProfile();
    setupProfileForm();

    // Payments page
    loadPayments();
});

/* ─── Complaints ─────────────────────────────────────────────────────────── */
async function loadComplaints() {
    const tbody = document.getElementById('complaints-tbody');
    if (!tbody) return;

    const res = await apiCall('/api/student/complaints');
    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted">No complaints filed yet.</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.map(c => `
        <tr>
            <td><strong>${c.title}</strong></td>
            <td>${c.pg_name}</td>
            <td>${c.description?.substring(0, 60)}…</td>
            <td><span class="badge badge-${c.status === 'open' ? 'open' : c.status === 'resolved' ? 'resolved' : 'pending'}">${c.status}</span></td>
            <td>${formatDate(c.created_at)}</td>
        </tr>
    `).join('');
}

function setupComplaintForm() {
    const form = document.getElementById('complaint-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = form.querySelector('button[type="submit"]');
        const pg_id     = document.getElementById('complaint-pg-id')?.value;
        const title     = document.getElementById('complaint-title')?.value.trim();
        const description = document.getElementById('complaint-desc')?.value.trim();

        if (!pg_id || !title || !description) {
            showToast('Please fill all fields', 'error');
            return;
        }
        const orig = btn.innerHTML;
        btn.innerHTML = '<span class="spinner"></span> Submitting…';
        btn.disabled = true;

        const res = await apiCall('/api/student/complaints', 'POST', { pg_id: parseInt(pg_id), title, description });
        btn.innerHTML = orig;
        btn.disabled = false;

        if (res.success) {
            showToast('Complaint filed successfully!', 'success');
            form.reset();
            loadComplaints();
        } else {
            showToast(res.message || 'Failed to file complaint', 'error');
        }
    });
}

/* ─── Payments ───────────────────────────────────────────────────────────── */
async function loadPayments() {
    const tbody = document.getElementById('all-payments-tbody');
    if (!tbody) return;

    const res = await apiCall('/api/student/payments');
    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No payment records yet.</td></tr>`;
        return;
    }

    const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    tbody.innerHTML = res.data.map(p => `
        <tr>
            <td>${months[p.month - 1]} ${p.year}</td>
            <td>${p.pg_name || '—'}</td>
            <td>₹${p.amount.toLocaleString('en-IN')}</td>
            <td><span class="badge badge-${p.status === 'paid' ? 'approved' : 'pending'}">${p.status}</span></td>
            <td>${p.receipt_number || '—'}</td>
            <td>${p.status === 'pending'
                ? `<button class="btn btn-primary btn-sm" onclick="payNow(${p.id}, this)">Pay Now</button>`
                : `<span class="text-muted">${formatDate(p.paid_at)}</span>`}
            </td>
        </tr>
    `).join('');
}

async function payNow(paymentId, btn) {
    const orig = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span>';
    btn.disabled = true;

    const res = await apiCall(`/api/student/payments/${paymentId}/pay`, 'POST');
    if (res.success) {
        showToast(`Payment successful! Receipt: ${res.data.receipt_number}`, 'success');
        loadPayments();
    } else {
        showToast(res.message || 'Payment failed', 'error');
        btn.innerHTML = orig;
        btn.disabled = false;
    }
}

/* ─── Profile ────────────────────────────────────────────────────────────── */
async function loadProfile() {
    const el = document.getElementById('profile-details');
    if (!el) return;

    const res = await apiCall('/api/auth/me');
    if (!res.success) return;

    const u = res.data;
    // Populate avatar initials
    const avatar = document.getElementById('profile-avatar');
    if (avatar) avatar.textContent = u.name?.charAt(0).toUpperCase() || '?';

    // Populate fields
    setField('profile-name',  u.name);
    setField('profile-email', u.email);
    setField('profile-role',  u.role?.charAt(0).toUpperCase() + u.role?.slice(1));
}

function setField(id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = val || '—';
}

function setupProfileForm() {
    const form = document.getElementById('edit-profile-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        showToast('Profile update is not yet implemented.', 'info');
    });
}

/* ─── Owner-specific JS ──────────────────────────────────────────────────── */

// My PGs page
async function loadMyPGs() {
    const grid = document.getElementById('my-pgs-grid');
    if (!grid) return;

    const res = await apiCall('/api/owner/pgs');
    if (!res.success || !res.data?.length) {
        grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1">
            <div class="empty-icon">🏠</div>
            <h3>No PGs Listed Yet</h3>
            <p>Add your first PG to get started.</p>
            <a href="/owner/add-pg" class="btn btn-primary mt-2">Add PG</a>
        </div>`;
        return;
    }

    grid.innerHTML = res.data.map(pg => `
        <div class="pg-list-card">
            <div class="pg-list-card-img">🏠</div>
            <div class="pg-list-card-body">
                <div class="pg-list-card-title">${pg.name}</div>
                <div class="pg-list-card-city">📍 ${pg.city}</div>
                <div class="pg-list-card-meta">
                    <span>₹${pg.rent_min}–₹${pg.rent_max}/mo</span>
                    <span class="badge badge-${pg.is_approved ? 'approved' : 'pending'}">
                        ${pg.is_approved ? 'Approved' : 'Pending'}
                    </span>
                </div>
                <div class="pg-list-card-meta">
                    <span class="text-muted">${pg.room_count} rooms · ${pg.occupied} occupied</span>
                    <span class="badge badge-${pg.gender_allowed}">${pg.gender_allowed}</span>
                </div>
            </div>
            <div class="pg-list-card-footer">
                <a href="/owner/rooms?pg=${pg.id}" class="btn btn-secondary btn-sm">Manage Rooms</a>
            </div>
        </div>
    `).join('');
}

// Owner Payments page
async function loadOwnerPayments() {
    const tbody = document.getElementById('owner-payments-tbody');
    if (!tbody) return;

    const res = await apiCall('/api/owner/payments');
    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No payment records yet.</td></tr>`;
        return;
    }
    const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    tbody.innerHTML = res.data.map(p => `
        <tr>
            <td>${p.student_name}</td>
            <td>${p.pg_name} — Room ${p.room_number}</td>
            <td>${months[p.month-1]} ${p.year}</td>
            <td>₹${p.amount.toLocaleString('en-IN')}</td>
            <td><span class="badge badge-${p.status === 'paid' ? 'approved' : 'pending'}">${p.status}</span></td>
            <td>${p.receipt_number || '—'}</td>
        </tr>
    `).join('');
}

/* ─── Admin Users page ───────────────────────────────────────────────────── */
async function loadAdminUsers(roleFilter = '') {
    const tbody = document.getElementById('users-tbody');
    if (!tbody) return;

    const url = roleFilter ? `/api/admin/users?role=${roleFilter}` : '/api/admin/users';
    const res = await apiCall(url);
    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No users found.</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.map(u => `
        <tr>
            <td>${u.name}</td>
            <td>${u.email}</td>
            <td><span class="badge badge-${u.role === 'admin' ? 'resolved' : u.role === 'owner' ? 'pending' : 'approved'}">${u.role}</span></td>
            <td>${u.phone || '—'}</td>
            <td><span class="badge badge-${u.gender}">${u.gender || '—'}</span></td>
            <td>${formatDate(u.created_at)}</td>
        </tr>
    `).join('');
}

/* ─── Admin all PGs ──────────────────────────────────────────────────────── */
async function loadAdminPGs(approvedFilter = '') {
    const tbody = document.getElementById('admin-pgs-tbody');
    if (!tbody) return;

    const url = approvedFilter ? `/api/admin/pgs?approved=${approvedFilter}` : '/api/admin/pgs';
    const res = await apiCall(url);
    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No PGs found.</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.map(pg => `
        <tr>
            <td>${pg.name}</td>
            <td>${pg.city}</td>
            <td>${pg.owner_name}</td>
            <td>₹${pg.rent_min}–₹${pg.rent_max}/mo</td>
            <td><span class="badge badge-${pg.gender_allowed}">${pg.gender_allowed}</span></td>
            <td><span class="badge badge-${pg.is_approved ? 'approved' : 'pending'}">${pg.is_approved ? 'Approved' : 'Pending'}</span></td>
            <td>
                <div class="approval-actions">
                    ${!pg.is_approved ? `<button class="btn btn-success btn-sm" onclick="adminApprovePg(${pg.id})">Approve</button>` : ''}
                    <button class="btn btn-danger btn-sm" onclick="adminRejectPg(${pg.id})">Remove</button>
                </div>
            </td>
        </tr>
    `).join('');
}

/* ─── Admin all complaints ───────────────────────────────────────────────── */
async function loadAdminComplaints(statusFilter = '') {
    const tbody = document.getElementById('admin-complaints-tbody');
    if (!tbody) return;

    const url = statusFilter ? `/api/admin/complaints?status=${statusFilter}` : '/api/admin/complaints';
    const res = await apiCall(url);
    if (!res.success || !res.data?.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No complaints found.</td></tr>`;
        return;
    }
    tbody.innerHTML = res.data.map(c => `
        <tr>
            <td><strong>${c.title}</strong></td>
            <td>${c.student_name}</td>
            <td>${c.pg_name}</td>
            <td style="max-width:200px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${c.description}</td>
            <td><span class="badge badge-${c.status === 'open' ? 'open' : c.status === 'resolved' ? 'resolved' : 'pending'}">${c.status}</span></td>
            <td>
                ${c.status !== 'resolved'
                    ? `<button class="btn btn-primary btn-sm" onclick="resolveComplaint(${c.id})">Resolve</button>`
                    : `<span class="text-muted">${formatDate(c.resolved_at)}</span>`}
            </td>
        </tr>
    `).join('');
}

async function resolveComplaint(id) {
    const res = await apiCall(`/api/admin/complaints/${id}/resolve`, 'PUT');
    if (res.success) {
        showToast('Complaint resolved!', 'success');
        loadAdminComplaints();
    } else {
        showToast(res.message || 'Failed', 'error');
    }
}

/* ─── Add PG multi-step form ─────────────────────────────────────────────── */
let currentStep = 1;
const totalSteps = 4;
let addPGData = {};

function goToStep(n) {
    if (n < 1 || n > totalSteps) return;
    document.querySelectorAll('.step-form-section').forEach((s, i) => {
        s.classList.toggle('active', i + 1 === n);
    });
    document.querySelectorAll('.step-item').forEach((s, i) => {
        s.classList.remove('active', 'done');
        if (i + 1 === n) s.classList.add('active');
        if (i + 1 < n) s.classList.add('done');
    });
    document.querySelectorAll('.step-line').forEach((l, i) => {
        l.classList.toggle('done', i + 1 < n);
    });
    currentStep = n;
}

function nextStep() {
    if (currentStep === 1) {
        const name = document.getElementById('pg-name')?.value.trim();
        const city = document.getElementById('pg-city')?.value.trim();
        if (!name || !city) { showToast('Name and City are required', 'error'); return; }
    }
    goToStep(currentStep + 1);
}
function prevStep() { goToStep(currentStep - 1); }

async function submitAddPG(e) {
    e?.preventDefault();
    const btn = document.getElementById('submit-pg-btn');
    const orig = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> Submitting…';
    btn.disabled = true;

    const amenities = Array.from(document.querySelectorAll('input[name="pg-amenity"]:checked')).map(b => b.value);
    const lat = document.getElementById('pg-lat')?.value;
    const lng = document.getElementById('pg-lng')?.value;

    const payload = {
        name:           document.getElementById('pg-name')?.value.trim(),
        address:        document.getElementById('pg-address')?.value.trim(),
        city:           document.getElementById('pg-city')?.value.trim(),
        description:    document.getElementById('pg-desc')?.value.trim(),
        gender_allowed: document.getElementById('pg-gender')?.value,
        rent_min:       parseInt(document.getElementById('pg-rent-min')?.value),
        rent_max:       parseInt(document.getElementById('pg-rent-max')?.value),
        amenities,
        latitude:       lat ? parseFloat(lat) : null,
        longitude:      lng ? parseFloat(lng) : null,
    };

    const res = await apiCall('/api/owner/pgs', 'POST', payload);
    btn.innerHTML = orig;
    btn.disabled = false;

    if (res.success) {
        showToast('PG submitted for admin approval!', 'success');
        setTimeout(() => { window.location.href = '/owner/pgs'; }, 1500);
    } else {
        showToast(res.message || 'Submission failed', 'error');
    }
}

/* ─── Google Maps location picker (Add PG Step 3) ────────────────────────── */
let pickerMap = null;
let pickerMarker = null;

function initLocationPicker() {
    const el = document.getElementById('location-map');
    if (!el || typeof google === 'undefined') return;

    pickerMap = new google.maps.Map(el, {
        center: { lat: 28.6139, lng: 77.2090 },
        zoom: 12,
    });

    pickerMap.addListener('click', (e) => {
        const lat = e.latLng.lat();
        const lng = e.latLng.lng();
        document.getElementById('pg-lat').value = lat.toFixed(8);
        document.getElementById('pg-lng').value = lng.toFixed(8);

        if (pickerMarker) pickerMarker.setMap(null);
        pickerMarker = new google.maps.Marker({ position: e.latLng, map: pickerMap, title: 'PG Location' });
    });
}
