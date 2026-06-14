"""
Student blueprint — all routes require a valid JWT cookie with role='student'.
CSRF is disabled in dev; re-enable JWT_COOKIE_CSRF_PROTECT in production.
"""
import json
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from models.db import get_db_connection, get_cursor
from models.sentiment import predict_sentiment

student_bp = Blueprint('student', __name__)

# ── helper ──────────────────────────────────────────────────────────────────

def require_student(identity):
    """Return (None, error_response) or (identity, None)."""
    if identity.get('role') != 'student':
        return None, (jsonify({"success": False, "data": None,
                               "message": "Access denied: students only"}), 403)
    return identity, None


# ── Dashboard stats ──────────────────────────────────────────────────────────

@student_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def dashboard():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        # Active booking status
        cursor.execute(
            "SELECT status FROM bookings WHERE student_id=%s ORDER BY applied_at DESC LIMIT 1",
            (sid,))
        booking = cursor.fetchone()

        # Pending payments count
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM payments WHERE student_id=%s AND status='pending'",
            (sid,))
        pending_payments = cursor.fetchone()['cnt']

        # Open complaints count
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM complaints WHERE student_id=%s AND status='open'",
            (sid,))
        open_complaints = cursor.fetchone()['cnt']

        # Reviews given
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM reviews WHERE student_id=%s", (sid,))
        reviews_given = cursor.fetchone()['cnt']

        data = {
            "booking_status": booking['status'] if booking else "none",
            "pending_payments": pending_payments,
            "open_complaints": open_complaints,
            "reviews_given": reviews_given,
        }
        return jsonify({"success": True, "data": data, "message": "Dashboard loaded"}), 200
    except Exception as e:
        print(f"Student dashboard error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Active booking ────────────────────────────────────────────────────────────

@student_bp.route('/booking', methods=['GET'])
@jwt_required()
def get_booking():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT b.id, b.status, b.applied_at, b.approved_at, b.move_in_date,
                   r.room_number, r.rent, r.capacity, r.occupied,
                   p.name AS pg_name, p.address, p.city
            FROM bookings b
            JOIN rooms r ON r.id = b.room_id
            JOIN pgs p ON p.id = b.pg_id
            WHERE b.student_id = %s
            ORDER BY b.applied_at DESC
            LIMIT 1
        """, (sid,))
        booking = cursor.fetchone()

        # Serialize datetime objects
        if booking:
            for key in ['applied_at', 'approved_at', 'move_in_date']:
                if booking.get(key):
                    booking[key] = str(booking[key])

        return jsonify({"success": True, "data": booking, "message": "Booking fetched"}), 200
    except Exception as e:
        print(f"Get booking error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Create booking ────────────────────────────────────────────────────────────

@student_bp.route('/bookings', methods=['POST'])
@jwt_required()
def create_booking():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    data = request.get_json() or {}
    room_id = data.get('room_id')
    pg_id = data.get('pg_id')
    move_in_date = data.get('move_in_date')

    if not all([room_id, pg_id]):
        return jsonify({"success": False, "data": None, "message": "room_id and pg_id required"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        # Check for existing active booking
        cursor.execute(
            "SELECT id FROM bookings WHERE student_id=%s AND status IN ('pending','approved')",
            (sid,))
        if cursor.fetchone():
            return jsonify({"success": False, "data": None,
                            "message": "You already have an active booking"}), 409

        # Verify room is available
        cursor.execute(
            "SELECT capacity, occupied, status FROM rooms WHERE id=%s AND pg_id=%s",
            (room_id, pg_id))
        room = cursor.fetchone()
        if not room:
            return jsonify({"success": False, "data": None, "message": "Room not found"}), 404
        if room['status'] != 'available' or room['occupied'] >= room['capacity']:
            return jsonify({"success": False, "data": None, "message": "Room is not available"}), 409

        cursor.execute("""
            INSERT INTO bookings (student_id, room_id, pg_id, move_in_date)
            VALUES (%s, %s, %s, %s)
        """, (sid, room_id, pg_id, move_in_date))
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "Booking request submitted"}), 201
    except Exception as e:
        print(f"Create booking error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Payments ──────────────────────────────────────────────────────────────────

@student_bp.route('/payments', methods=['GET'])
@jwt_required()
def get_payments():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT py.id, py.amount, py.month, py.year, py.status,
                   py.receipt_number, py.paid_at,
                   p.name AS pg_name
            FROM payments py
            JOIN bookings b ON b.id = py.booking_id
            JOIN pgs p ON p.id = b.pg_id
            WHERE py.student_id = %s
            ORDER BY py.year DESC, py.month DESC
        """, (sid,))
        payments = cursor.fetchall()
        for pay in payments:
            if pay.get('paid_at'):
                pay['paid_at'] = str(pay['paid_at'])
        return jsonify({"success": True, "data": payments, "message": "Payments fetched"}), 200
    except Exception as e:
        print(f"Get payments error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@student_bp.route('/payments/<int:payment_id>/pay', methods=['POST'])
@jwt_required()
def pay_payment(payment_id):
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute(
            "SELECT id, status FROM payments WHERE id=%s AND student_id=%s",
            (payment_id, sid))
        pay = cursor.fetchone()
        if not pay:
            return jsonify({"success": False, "data": None, "message": "Payment not found"}), 404
        if pay['status'] == 'paid':
            return jsonify({"success": False, "data": None, "message": "Already paid"}), 409

        # Generate unique receipt number
        receipt = f"REC-{uuid.uuid4().hex[:8].upper()}"
        cursor.execute("""
            UPDATE payments
            SET status='paid', receipt_number=%s, paid_at=NOW()
            WHERE id=%s
        """, (receipt, payment_id))
        conn.commit()
        return jsonify({"success": True, "data": {"receipt_number": receipt},
                        "message": "Payment successful"}), 200
    except Exception as e:
        print(f"Pay error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Complaints ────────────────────────────────────────────────────────────────

@student_bp.route('/complaints', methods=['POST'])
@jwt_required()
def file_complaint():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    data = request.get_json() or {}
    pg_id = data.get('pg_id')
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()

    if not all([pg_id, title, description]):
        return jsonify({"success": False, "data": None,
                        "message": "pg_id, title, and description are required"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            INSERT INTO complaints (student_id, pg_id, title, description)
            VALUES (%s, %s, %s, %s)
        """, (sid, pg_id, title, description))
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "Complaint filed"}), 201
    except Exception as e:
        print(f"File complaint error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@student_bp.route('/complaints', methods=['GET'])
@jwt_required()
def get_complaints():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT c.id, c.title, c.description, c.status, c.created_at, c.resolved_at,
                   p.name AS pg_name
            FROM complaints c
            JOIN pgs p ON p.id = c.pg_id
            WHERE c.student_id = %s
            ORDER BY c.created_at DESC
        """, (sid,))
        complaints = cursor.fetchall()
        for comp in complaints:
            comp['created_at'] = str(comp['created_at'])
            if comp.get('resolved_at'):
                comp['resolved_at'] = str(comp['resolved_at'])
        return jsonify({"success": True, "data": complaints, "message": "Complaints fetched"}), 200
    except Exception as e:
        print(f"Get complaints error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Reviews ───────────────────────────────────────────────────────────────────

@student_bp.route('/reviews', methods=['POST'])
@jwt_required()
def submit_review():
    identity = get_jwt()
    _, err = require_student(identity)
    if err:
        return err

    sid = identity['id']
    data = request.get_json() or {}
    pg_id = data.get('pg_id')
    rating = data.get('rating')
    comment = data.get('comment', '')

    if not pg_id or rating is None:
        return jsonify({"success": False, "data": None,
                        "message": "pg_id and rating (1-5) are required"}), 400
    if not isinstance(rating, int) or rating < 1 or rating > 5:
        return jsonify({"success": False, "data": None,
                        "message": "Rating must be an integer between 1 and 5"}), 400

    sentiment = predict_sentiment(comment)

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        # Upsert — one review per student per PG
        cursor.execute(
            "SELECT id FROM reviews WHERE student_id=%s AND pg_id=%s", (sid, pg_id))
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE reviews SET rating=%s, comment=%s, sentiment=%s WHERE id=%s",
                (rating, comment, sentiment, existing['id']))
        else:
            cursor.execute(
                "INSERT INTO reviews (student_id, pg_id, rating, comment, sentiment) VALUES (%s,%s,%s,%s,%s)",
                (sid, pg_id, rating, comment, sentiment))

        # Refresh average rating on PG
        cursor.execute(
            "UPDATE pgs SET rating=(SELECT AVG(rating) FROM reviews WHERE pg_id=%s) WHERE id=%s",
            (pg_id, pg_id))
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "Review submitted"}), 201
    except Exception as e:
        print(f"Submit review error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Public PG Search (no auth required) ──────────────────────────────────────

@student_bp.route('/pgs/search', methods=['GET'])
def search_pgs():
    city = request.args.get('city', '').strip()
    min_rent = request.args.get('min_rent', 0, type=int)
    max_rent = request.args.get('max_rent', 999999, type=int)
    gender = request.args.get('gender', '')
    amenities_raw = request.args.get('amenities', '')
    sort = request.args.get('sort', 'rating_desc')

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        conditions = ["p.is_approved = 1", "p.rent_min <= %s", "p.rent_max >= %s"]
        params = [max_rent, min_rent]

        if city:
            conditions.append("p.city LIKE %s")
            params.append(f"%{city}%")

        if gender and gender in ['male', 'female', 'both']:
            conditions.append("(p.gender_allowed = %s OR p.gender_allowed = 'both')")
            params.append(gender)

        where_clause = " AND ".join(conditions)

        order_map = {
            'rating_desc': 'p.rating DESC',
            'price_asc': 'p.rent_min ASC',
            'price_desc': 'p.rent_max DESC',
        }
        order_by = order_map.get(sort, 'p.rating DESC')

        query = f"""
            SELECT p.id, p.name, p.address, p.city, p.latitude, p.longitude,
                   p.gender_allowed, p.rent_min, p.rent_max, p.amenities,
                   p.images, p.rating, p.description,
                   u.name AS owner_name
            FROM pgs p
            JOIN users u ON u.id = p.owner_id
            WHERE {where_clause}
            ORDER BY {order_by}
            LIMIT 50
        """
        cursor.execute(query, params)
        pgs = cursor.fetchall()

        # Deserialise JSON columns
        for pg in pgs:
            pg['amenities'] = json.loads(pg['amenities']) if pg.get('amenities') else []
            pg['images'] = json.loads(pg['images']) if pg.get('images') else []

            # Amenity filter (post-query for JSON column compatibility)
            if amenities_raw:
                required = [a.strip().lower() for a in amenities_raw.split(',')]
                pg_amenities = [a.lower() for a in pg['amenities']]
                if not all(r in pg_amenities for r in required):
                    pg['_exclude'] = True

        pgs = [pg for pg in pgs if not pg.get('_exclude')]
        for pg in pgs:
            pg.pop('_exclude', None)

        return jsonify({"success": True, "data": pgs, "message": f"{len(pgs)} PGs found"}), 200
    except Exception as e:
        print(f"Search PGs error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@student_bp.route('/pgs/<int:pg_id>', methods=['GET'])
def get_pg_detail(pg_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT p.*, u.name AS owner_name, u.phone AS owner_phone
            FROM pgs p JOIN users u ON u.id = p.owner_id
            WHERE p.id = %s AND p.is_approved = 1
        """, (pg_id,))
        pg = cursor.fetchone()
        if not pg:
            return jsonify({"success": False, "data": None, "message": "PG not found"}), 404

        pg['amenities'] = json.loads(pg['amenities']) if pg.get('amenities') else []
        pg['images'] = json.loads(pg['images']) if pg.get('images') else []
        if pg.get('created_at'):
            pg['created_at'] = str(pg['created_at'])

        # Rooms
        cursor.execute(
            "SELECT id, room_number, capacity, occupied, rent, status, amenities FROM rooms WHERE pg_id=%s",
            (pg_id,))
        rooms = cursor.fetchall()
        for r in rooms:
            r['amenities'] = json.loads(r['amenities']) if r.get('amenities') else []

        # Reviews
        cursor.execute("""
            SELECT rv.rating, rv.comment, rv.sentiment, rv.created_at, u.name AS reviewer
            FROM reviews rv JOIN users u ON u.id = rv.student_id
            WHERE rv.pg_id = %s ORDER BY rv.created_at DESC LIMIT 10
        """, (pg_id,))
        reviews = cursor.fetchall()
        for rv in reviews:
            rv['created_at'] = str(rv['created_at'])

        pg['rooms'] = rooms
        pg['reviews'] = reviews
        return jsonify({"success": True, "data": pg, "message": "PG detail fetched"}), 200
    except Exception as e:
        print(f"PG detail error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()
