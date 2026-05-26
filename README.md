# PGify – Smart PG & Hostel Management Platform

**Team**: Bit-wise | Shubham Joshi (Lead), Radhika Rastogi, Neha Tyagi

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python Flask 3.0, Flask-JWT-Extended, Flask-Bcrypt, Flask-CORS |
| Database | MySQL (via XAMPP) — raw SQL, no ORM |
| Frontend | Vanilla HTML5, CSS3, JavaScript (ES2022) |
| Auth | JWT stored in httpOnly cookies |
| Charts | Chart.js via CDN |
| Maps | Google Maps JavaScript API |
| Images | Cloudinary SDK |

---

## Prerequisites

- Python 3.10+
- XAMPP (Apache + MySQL running)
- pip

---

## Setup Steps

### 1. Clone / Extract Project
```
d:/PGify/pgify/
```

### 2. Setup Database via phpMyAdmin
1. Start Apache + MySQL in XAMPP Control Panel
2. Open: http://localhost/phpmyadmin
3. Click **Import** → choose `database/pgify.sql` → Go

This creates the `pgify` database with all tables and seed users:
- Admin: `admin@pgify.com` / `Admin@123`
- Student: `student@pgify.com` / `Admin@123` (for testing)
- Owner: `owner@pgify.com` / `Admin@123` (for testing)

> ⚠️ **IMPORTANT**: The bcrypt hashes in pgify.sql are placeholder hashes. Run the seed script below to generate the correct hashes.

### 3. Generate Correct Admin Password Hash
```bash
cd d:/PGify/pgify
venv\Scripts\activate
python -c "from flask_bcrypt import Bcrypt; b=Bcrypt(); h=b.generate_password_hash('Admin@123').decode(); print(h)"
```
Copy the output hash and update the INSERT statements in `database/pgify.sql`, then re-import.

Alternatively, just register via the web UI at http://localhost:5000/register.

### 4. Configure Environment
```bash
# .env already provided — review and set your API keys
# For basic local dev, no changes needed (MySQL root with no password)
```

### 5. Install Dependencies
```bash
cd d:/PGify/pgify
venv\Scripts\activate          # or: python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
```

### 6. Run the Server
```bash
python app.py
```

Open: **http://localhost:5000**

---

## API Endpoints Reference

### Auth
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register` | ✗ | Register new user |
| POST | `/api/auth/login` | ✗ | Login → sets JWT cookie |
| POST | `/api/auth/logout` | ✓ | Logout → clears cookie |
| GET  | `/api/auth/me` | ✓ | Get current user |

### Public
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/student/pgs/search` | ✗ | Search approved PGs |
| GET | `/api/student/pgs/<id>` | ✗ | PG detail with rooms & reviews |

### Student (role=student)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET  | `/api/student/dashboard` | ✓ | Dashboard stats |
| GET  | `/api/student/booking` | ✓ | Current booking |
| POST | `/api/student/bookings` | ✓ | Create booking request |
| GET  | `/api/student/payments` | ✓ | Payment history |
| POST | `/api/student/payments/<id>/pay` | ✓ | Pay & get receipt |
| POST | `/api/student/complaints` | ✓ | File complaint |
| GET  | `/api/student/complaints` | ✓ | List complaints |
| POST | `/api/student/reviews` | ✓ | Submit review |

### Owner (role=owner)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET  | `/api/owner/dashboard` | ✓ | Dashboard stats + charts |
| POST | `/api/owner/pgs` | ✓ | Add PG listing |
| GET  | `/api/owner/pgs` | ✓ | List owner's PGs |
| PUT  | `/api/owner/pgs/<id>` | ✓ | Edit PG |
| POST | `/api/owner/pgs/<id>/rooms` | ✓ | Add room |
| GET  | `/api/owner/pgs/<id>/rooms` | ✓ | List rooms |
| GET  | `/api/owner/bookings` | ✓ | All booking requests |
| PUT  | `/api/owner/bookings/<id>` | ✓ | Approve / Reject |
| GET  | `/api/owner/payments` | ✓ | Payment records |

### Admin (role=admin)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET  | `/api/admin/dashboard` | ✓ | Platform stats |
| GET  | `/api/admin/users` | ✓ | All users (filter: ?role=) |
| GET  | `/api/admin/pgs` | ✓ | All PGs (filter: ?approved=false) |
| PUT  | `/api/admin/pgs/<id>/approve` | ✓ | Approve PG |
| PUT  | `/api/admin/pgs/<id>/reject` | ✓ | Reject & remove PG |
| GET  | `/api/admin/complaints` | ✓ | All complaints (filter: ?status=) |
| PUT  | `/api/admin/complaints/<id>/resolve` | ✓ | Resolve complaint |

---

## Project Structure

```
pgify/
├── .env                    # Secrets (not committed)
├── .gitignore
├── app.py                  # Flask entry point + page routes
├── config.py               # Config class from .env
├── requirements.txt
├── README.md
├── database/
│   └── pgify.sql           # Schema + seed data
├── models/
│   ├── __init__.py
│   └── db.py               # MySQL connection helper
├── routes/
│   ├── __init__.py
│   ├── auth.py             # Authentication endpoints
│   ├── student.py          # Student + public search endpoints
│   ├── owner.py            # Owner management endpoints
│   └── admin.py            # Admin control endpoints
├── static/
│   ├── css/
│   │   ├── style.css       # Global design system
│   │   ├── dashboard.css   # Dashboard-specific styles
│   │   └── auth.css        # Login/register glassmorphism
│   ├── js/
│   │   ├── main.js         # Theme, sidebar, toast, API helper
│   │   ├── auth.js         # Login/register form handlers
│   │   ├── dashboard.js    # Chart.js charts, stat loaders
│   │   ├── search.js       # PG search, filters, Maps
│   │   └── booking.js      # Booking workflow, admin tables
│   └── assets/
│       └── logo.svg
└── templates/
    ├── index.html           # Homepage
    ├── login.html
    ├── register.html
    ├── errors/
    │   ├── 404.html
    │   ├── 403.html
    │   └── 500.html
    ├── student/
    │   ├── dashboard.html
    │   ├── search.html
    │   ├── booking.html
    │   ├── complaints.html
    │   └── profile.html
    ├── owner/
    │   ├── dashboard.html
    │   ├── my_pgs.html
    │   ├── add_pg.html
    │   ├── rooms.html
    │   └── payments.html
    └── admin/
        ├── dashboard.html
        ├── users.html
        ├── pgs.html
        └── complaints.html
```

---

## Default Accounts (after seeding)

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@pgify.com | Admin@123 |
| Student (test) | student@pgify.com | Admin@123 |
| Owner (test) | owner@pgify.com | Admin@123 |

> All test users share the same password for demo purposes. Change in production.

---

## Google Maps Integration

1. Get an API key from [Google Cloud Console](https://console.cloud.google.com/)
2. Add to `.env`: `GOOGLE_MAPS_API_KEY=your_key`
3. Uncomment the Maps script tags in:
   - `templates/student/search.html`
   - `templates/owner/add_pg.html`

---

## Cloudinary Image Upload

1. Create account at [cloudinary.com](https://cloudinary.com)
2. Add keys to `.env`
3. Implement `POST /api/owner/pgs/<id>/images` endpoint using cloudinary SDK

---

## Security Notes

- JWT stored in httpOnly cookies — never accessible via JavaScript (XSS safe)
- CSRF protection disabled in dev (`JWT_COOKIE_CSRF_PROTECT = False`) — enable in production
- All passwords bcrypt-hashed with cost factor 12
- Parameterized SQL everywhere — no SQL injection possible
- Role checks on every protected endpoint
