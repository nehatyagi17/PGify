// search.js — PG search page: filter form, result cards, detail modal, Google Maps

let map = null;
let markers = [];
let currentPGId = null;

document.addEventListener('DOMContentLoaded', () => {
    setupRentSlider();
    setupFilters();
    // Auto-run search on load with empty filters
    searchPGs();
});

/* ─── Rent slider ────────────────────────────────────────────────────────── */
function setupRentSlider() {
    const minSlider = document.getElementById('min-rent');
    const maxSlider = document.getElementById('max-rent');
    const minLabel  = document.getElementById('min-rent-label');
    const maxLabel  = document.getElementById('max-rent-label');
    if (!minSlider || !maxSlider) return;

    function updateLabels() {
        let min = parseInt(minSlider.value);
        let max = parseInt(maxSlider.value);
        if (min > max) { [minSlider.value, maxSlider.value] = [max, min]; min = max; }
        if (minLabel) minLabel.textContent = '₹' + Number(min).toLocaleString('en-IN');
        if (maxLabel) maxLabel.textContent = '₹' + Number(max).toLocaleString('en-IN');
    }
    minSlider.addEventListener('input', updateLabels);
    maxSlider.addEventListener('input', updateLabels);
    updateLabels();
}

/* ─── Filter form ────────────────────────────────────────────────────────── */
function setupFilters() {
    const form = document.getElementById('filter-form');
    if (form) {
        form.addEventListener('submit', (e) => {
            e.preventDefault();
            searchPGs();
        });
    }
    const resetBtn = document.getElementById('filter-reset');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            document.getElementById('filter-form')?.reset();
            document.getElementById('min-rent-label').textContent = '₹0';
            document.getElementById('max-rent-label').textContent = '₹20,000';
            searchPGs();
        });
    }
}

/* ─── Main search function ───────────────────────────────────────────────── */
async function searchPGs() {
    const city     = document.getElementById('city-input')?.value.trim() || '';
    const minRent  = document.getElementById('min-rent')?.value || 0;
    const maxRent  = document.getElementById('max-rent')?.value || 20000;
    const gender   = document.querySelector('input[name="gender"]:checked')?.value || '';
    const sort     = document.getElementById('sort-select')?.value || 'rating_desc';

    const amenityBoxes = document.querySelectorAll('input[name="amenity"]:checked');
    const amenities = Array.from(amenityBoxes).map(b => b.value).join(',');

    const params = new URLSearchParams({ city, min_rent: minRent, max_rent: maxRent, sort });
    if (gender) params.append('gender', gender);
    if (amenities) params.append('amenities', amenities);

    showSearchSkeleton();

    const res = await apiCall(`/api/student/pgs/search?${params}`);

    if (!res.success) {
        renderNoResults('Failed to fetch PGs. Please try again.');
        return;
    }

    renderResults(res.data);
    if (map) addMapMarkers(res.data);
}

/* ─── Skeleton ───────────────────────────────────────────────────────────── */
function showSearchSkeleton() {
    const grid = document.getElementById('result-grid');
    if (!grid) return;
    grid.innerHTML = Array(6).fill('').map(() => `
        <div class="skeleton-pg-card">
            <div class="skeleton skeleton-pg-img"></div>
            <div class="skeleton-pg-body">
                <div class="skeleton skeleton-text mb-2" style="width:70%"></div>
                <div class="skeleton skeleton-text mb-2" style="width:50%"></div>
                <div class="skeleton skeleton-text" style="width:40%"></div>
            </div>
        </div>
    `).join('');
}

/* ─── Render result cards ────────────────────────────────────────────────── */
function renderResults(pgs) {
    const grid    = document.getElementById('result-grid');
    const countEl = document.getElementById('result-count');
    if (!grid) return;

    if (countEl) countEl.textContent = `${pgs.length} PG${pgs.length !== 1 ? 's' : ''} found`;

    if (!pgs.length) {
        renderNoResults('No PGs match your filters. Try adjusting the search criteria.');
        return;
    }

    grid.innerHTML = pgs.map(pg => {
        const imgSrc = pg.images?.[0] || '';
        const stars  = renderStars(pg.rating);
        return `
        <div class="pg-result-card" onclick="openPGModal(${pg.id})">
            <div class="pg-card-img">
                ${imgSrc ? `<img src="${imgSrc}" alt="${pg.name}">` : '🏠'}
                <span class="pg-card-gender-badge badge badge-${pg.gender_allowed}">${pg.gender_allowed}</span>
            </div>
            <div class="pg-card-body">
                <div class="pg-card-name">${pg.name}</div>
                <div class="pg-card-city">📍 ${pg.city}</div>
            </div>
            <div class="pg-card-footer">
                <div class="pg-price">₹${pg.rent_min.toLocaleString('en-IN')} – ₹${pg.rent_max.toLocaleString('en-IN')}/mo</div>
                <div class="pg-rating">${stars} <span>(${(pg.rating || 0).toFixed(1)})</span></div>
            </div>
        </div>`;
    }).join('');
}

function renderNoResults(msg) {
    const grid = document.getElementById('result-grid');
    if (grid) grid.innerHTML = `
        <div class="empty-state" style="grid-column:1/-1">
            <div class="empty-icon">🔍</div>
            <h3>No Results Found</h3>
            <p>${msg}</p>
        </div>`;
}

/* ─── PG Detail Modal ────────────────────────────────────────────────────── */
async function openPGModal(pgId) {
    currentPGId = pgId;
    const overlay = document.getElementById('pg-modal-overlay');
    if (!overlay) return;

    // Show loading state
    document.getElementById('modal-pg-name').textContent = 'Loading…';
    document.getElementById('modal-pg-body').innerHTML = `
        <div class="skeleton skeleton-card mb-2"></div>
        <div class="skeleton skeleton-text mb-2"></div>`;
    overlay.classList.add('active');

    const res = await apiCall(`/api/student/pgs/${pgId}`);
    if (!res.success) {
        document.getElementById('modal-pg-body').innerHTML =
            `<p class="text-danger">Failed to load PG details.</p>`;
        return;
    }
    renderModal(res.data);
}

function renderModal(pg) {
    document.getElementById('modal-pg-name').textContent = pg.name;

    const amenityIcons = {
        wifi: '📶', ac: '❄️', food: '🍽️', laundry: '👕',
        parking: '🅿️', cctv: '📹', geyser: '🚿', 'power backup': '⚡',
    };

    const amenitiesHtml = (pg.amenities || []).map(a =>
        `<span class="badge badge-resolved" style="margin:.2rem">${amenityIcons[a.toLowerCase()] || '✓'} ${a}</span>`
    ).join('');

    const roomsHtml = (pg.rooms || []).map(r => `
        <tr>
            <td>${r.room_number}</td>
            <td>${r.capacity} person${r.capacity > 1 ? 's' : ''}</td>
            <td>₹${r.rent.toLocaleString('en-IN')}/mo</td>
            <td><span class="badge badge-${r.status === 'available' ? 'approved' : 'rejected'}">${r.status}</span></td>
            <td>
                ${r.status === 'available'
                    ? `<button class="btn btn-primary btn-sm" onclick="bookRoom(${r.id},${pg.id})">Book</button>`
                    : '<span class="text-muted">Unavailable</span>'}
            </td>
        </tr>
    `).join('');

    const reviewsHtml = (pg.reviews || []).length
        ? (pg.reviews || []).map(rv => {
            const sentimentColors = {
                positive: 'background:rgba(16,185,129,0.15);color:#10b981;border:1px solid rgba(16,185,129,0.3)',
                neutral: 'background:rgba(107,114,128,0.15);color:#6b7280;border:1px solid rgba(107,114,128,0.3)',
                negative: 'background:rgba(239,68,68,0.15);color:#ef4444;border:1px solid rgba(239,68,68,0.3)'
            };
            const sStyle = sentimentColors[rv.sentiment] || sentimentColors.neutral;
            const sText = rv.sentiment ? (rv.sentiment.charAt(0).toUpperCase() + rv.sentiment.slice(1)) : 'Neutral';
            
            return `
            <div class="card" style="margin-bottom:.75rem;padding:1rem">
                <div class="d-flex justify-between align-center mb-1">
                    <strong>${rv.reviewer}</strong>
                    <div style="display:flex;align-items:center;gap:0.5rem">
                        <span class="badge" style="font-size:0.7rem;padding:0.1rem 0.4rem;border-radius:4px;font-weight:600;${sStyle}">${sText}</span>
                        <span>${renderStars(rv.rating)}</span>
                    </div>
                </div>
                <p style="font-size:.9rem;color:var(--muted)">${rv.comment || '—'}</p>
            </div>`;
        }).join('')
        : '<p class="text-muted">No reviews yet.</p>';

    document.getElementById('modal-pg-body').innerHTML = `
        <div class="mb-2">
            <p>📍 ${pg.address}, ${pg.city}</p>
            <p class="text-muted mt-1">${pg.description || ''}</p>
        </div>
        <div class="mb-2">
            <strong>Gender:</strong> <span class="badge badge-${pg.gender_allowed}">${pg.gender_allowed}</span>
            &nbsp; <strong>Rent:</strong> ₹${pg.rent_min.toLocaleString('en-IN')} – ₹${pg.rent_max.toLocaleString('en-IN')}/mo
            &nbsp; <strong>Rating:</strong> ${renderStars(pg.rating)} (${(pg.rating||0).toFixed(1)})
        </div>
        <div class="mb-3">
            <strong>Amenities:</strong><br>
            <div style="margin-top:.5rem">${amenitiesHtml || '<span class="text-muted">Not listed</span>'}</div>
        </div>
        <div id="modal-map" style="height:220px;border-radius:10px;border:1px solid var(--border);margin-bottom:1.5rem;background:var(--surface2);display:flex;align-items:center;justify-content:center;color:var(--muted);">
            📍 Map unavailable (add Google Maps API key)
        </div>
        <h4 style="margin-bottom:1rem">Available Rooms</h4>
        <div class="table-container mb-3">
            <table class="table-styled">
                <thead><tr><th>Room</th><th>Capacity</th><th>Rent</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>${roomsHtml || '<tr><td colspan="5" class="text-center text-muted">No rooms listed.</td></tr>'}</tbody>
            </table>
        </div>
        <h4 style="margin-bottom:1rem">Reviews</h4>
        ${reviewsHtml}
    `;

    // Try to init map if coordinates exist and API is loaded
    if (pg.latitude && pg.longitude && typeof google !== 'undefined') {
        initModalMap(pg.latitude, pg.longitude, pg.name);
    }
}

function initModalMap(lat, lng, name) {
    const el = document.getElementById('modal-map');
    if (!el) return;
    el.innerHTML = '';
    const center = { lat: parseFloat(lat), lng: parseFloat(lng) };
    const m = new google.maps.Map(el, { center, zoom: 15, disableDefaultUI: true });
    new google.maps.Marker({ position: center, map: m, title: name });
}

function closePGModal() {
    document.getElementById('pg-modal-overlay')?.classList.remove('active');
    currentPGId = null;
}

/* ─── Booking trigger ────────────────────────────────────────────────────── */
async function bookRoom(roomId, pgId) {
    const moveIn = prompt('Enter your preferred move-in date (YYYY-MM-DD):');
    if (!moveIn) return;
    const res = await apiCall('/api/student/bookings', 'POST', {
        room_id: roomId, pg_id: pgId, move_in_date: moveIn
    });
    if (res.success) {
        showToast('Booking request submitted! Owner will review shortly.', 'success');
        closePGModal();
    } else {
        showToast(res.message || 'Booking failed', 'error');
    }
}

/* ─── Google Maps markers for result set ─────────────────────────────────── */
function addMapMarkers(pgs) {
    // Clear existing markers
    markers.forEach(m => m.setMap(null));
    markers = [];

    const bounds = new google.maps.LatLngBounds();
    pgs.forEach(pg => {
        if (!pg.latitude || !pg.longitude) return;
        const pos = { lat: parseFloat(pg.latitude), lng: parseFloat(pg.longitude) };
        const marker = new google.maps.Marker({ position: pos, map, title: pg.name });
        const infoWindow = new google.maps.InfoWindow({
            content: `<strong>${pg.name}</strong><br>₹${pg.rent_min}–₹${pg.rent_max}/mo`,
        });
        marker.addListener('click', () => infoWindow.open(map, marker));
        markers.push(marker);
        bounds.extend(pos);
    });
    if (markers.length) map.fitBounds(bounds);
}

/* ─── Initialize map on search page ─────────────────────────────────────── */
function initSearchMap() {
    const el = document.getElementById('search-map');
    if (!el) return;
    map = new google.maps.Map(el, {
        center: { lat: 28.6139, lng: 77.2090 }, // Default: New Delhi
        zoom: 11,
        styles: document.documentElement.getAttribute('data-theme') === 'dark' ? darkMapStyle() : [],
    });
}

function darkMapStyle() {
    return [
        { elementType: 'geometry', stylers: [{ color: '#0a0f1e' }] },
        { elementType: 'labels.text.fill', stylers: [{ color: '#94a3b8' }] },
        { elementType: 'labels.text.stroke', stylers: [{ color: '#111827' }] },
        { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#1e293b' }] },
        { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#0f172a' }] },
    ];
}
