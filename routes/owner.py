"""
Owner blueprint — all routes require a valid JWT cookie with role='owner'.
Owners manage their PG listings, rooms, bookings, and view payments.
"""
import json
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from models.db import get_db_connection, get_cursor

owner_bp = Blueprint('owner', __name__)


def require_owner(identity):
    if identity.get('role') != 'owner':
        return None, (jsonify({"success": False, "data": None,
                               "message": "Access denied: owners only"}), 403)
    return identity, None


# ── Dashboard ─────────────────────────────────────────────────────────────────

@owner_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def dashboard():
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT COUNT(*) AS cnt FROM pgs WHERE owner_id=%s", (oid,))
        total_pgs = cursor.fetchone()['cnt']

        cursor.execute("""
            SELECT COUNT(*) AS cnt FROM rooms r
            JOIN pgs p ON p.id = r.pg_id WHERE p.owner_id=%s
        """, (oid,))
        total_rooms = cursor.fetchone()['cnt']

        cursor.execute("""
            SELECT COALESCE(SUM(r.occupied),0) AS cnt FROM rooms r
            JOIN pgs p ON p.id = r.pg_id WHERE p.owner_id=%s
        """, (oid,))
        occupied = cursor.fetchone()['cnt']

        cursor.execute("""
            SELECT COUNT(*) AS cnt FROM bookings b
            JOIN pgs p ON p.id = b.pg_id
            WHERE p.owner_id=%s AND b.status='pending'
        """, (oid,))
        pending_bookings = cursor.fetchone()['cnt']

        # Monthly revenue = sum of paid payments this month for owner's PGs
        cursor.execute("""
            SELECT COALESCE(SUM(py.amount),0) AS total
            FROM payments py
            JOIN bookings b ON b.id = py.booking_id
            JOIN pgs p ON p.id = b.pg_id
            WHERE p.owner_id=%s AND py.status='paid'
              AND py.month=MONTH(NOW()) AND py.year=YEAR(NOW())
        """, (oid,))
        monthly_revenue = cursor.fetchone()['total']

        # Revenue last 6 months (for chart)
        cursor.execute("""
            SELECT py.month, py.year, COALESCE(SUM(py.amount),0) AS revenue
            FROM payments py
            JOIN bookings b ON b.id = py.booking_id
            JOIN pgs p ON p.id = b.pg_id
            WHERE p.owner_id=%s AND py.status='paid'
              AND (py.year=YEAR(NOW()) OR py.year=YEAR(NOW())-1)
            GROUP BY py.year, py.month
            ORDER BY py.year ASC, py.month ASC
            LIMIT 6
        """, (oid,))
        revenue_chart = cursor.fetchall()

        # Occupancy per PG (for chart)
        cursor.execute("""
            SELECT p.name, 
                   COALESCE(SUM(r.occupied),0) AS occupied,
                   COALESCE(SUM(r.capacity),0) AS total
            FROM pgs p
            LEFT JOIN rooms r ON r.pg_id = p.id
            WHERE p.owner_id=%s
            GROUP BY p.id, p.name
        """, (oid,))
        occupancy_chart = cursor.fetchall()

        data = {
            "total_pgs": total_pgs,
            "total_rooms": total_rooms,
            "occupied": occupied,
            "pending_bookings": pending_bookings,
            "monthly_revenue": float(monthly_revenue),
            "revenue_chart": revenue_chart,
            "occupancy_chart": occupancy_chart,
        }
        return jsonify({"success": True, "data": data, "message": "Dashboard loaded"}), 200
    except Exception as e:
        print(f"Owner dashboard error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── PG CRUD ───────────────────────────────────────────────────────────────────

@owner_bp.route('/pgs', methods=['POST'])
@jwt_required()
def add_pg():
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    data = request.get_json() or {}

    required = ['name', 'address', 'city', 'gender_allowed', 'rent_min', 'rent_max']
    if not all(data.get(f) for f in required):
        return jsonify({"success": False, "data": None,
                        "message": "Missing required fields"}), 400

    amenities = json.dumps(data.get('amenities', []))
    images = json.dumps(data.get('images', []))

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            INSERT INTO pgs
              (owner_id, name, address, city, latitude, longitude, description,
               gender_allowed, rent_min, rent_max, amenities, images)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            oid,
            data['name'], data['address'], data['city'],
            data.get('latitude'), data.get('longitude'),
            data.get('description', ''),
            data['gender_allowed'],
            data['rent_min'], data['rent_max'],
            amenities, images
        ))
        conn.commit()
        new_id = cursor.lastrowid
        return jsonify({"success": True, "data": {"id": new_id},
                        "message": "PG listing submitted for approval"}), 201
    except Exception as e:
        print(f"Add PG error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@owner_bp.route('/pgs', methods=['GET'])
@jwt_required()
def list_pgs():
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT p.id, p.name, p.city, p.gender_allowed, p.rent_min, p.rent_max,
                   p.is_approved, p.rating, p.created_at,
                   COUNT(r.id) AS room_count,
                   COALESCE(SUM(r.occupied),0) AS occupied
            FROM pgs p
            LEFT JOIN rooms r ON r.pg_id = p.id
            WHERE p.owner_id = %s
            GROUP BY p.id
            ORDER BY p.created_at DESC
        """, (oid,))
        pgs = cursor.fetchall()
        for pg in pgs:
            pg['created_at'] = str(pg['created_at'])
            pg['is_approved'] = bool(pg['is_approved'])
        return jsonify({"success": True, "data": pgs, "message": "PGs fetched"}), 200
    except Exception as e:
        print(f"List PGs error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@owner_bp.route('/pgs/<int:pg_id>', methods=['PUT'])
@jwt_required()
def edit_pg(pg_id):
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    data = request.get_json() or {}

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT id FROM pgs WHERE id=%s AND owner_id=%s", (pg_id, oid))
        if not cursor.fetchone():
            return jsonify({"success": False, "data": None, "message": "PG not found"}), 404

        updates = []
        params = []
        editable = ['name', 'address', 'city', 'description', 'gender_allowed',
                    'rent_min', 'rent_max', 'latitude', 'longitude']
        for field in editable:
            if field in data:
                updates.append(f"{field}=%s")
                params.append(data[field])

        if 'amenities' in data:
            updates.append("amenities=%s")
            params.append(json.dumps(data['amenities']))

        if not updates:
            return jsonify({"success": False, "data": None,
                            "message": "No valid fields to update"}), 400

        params.append(pg_id)
        cursor.execute(f"UPDATE pgs SET {', '.join(updates)} WHERE id=%s", params)
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "PG updated"}), 200
    except Exception as e:
        print(f"Edit PG error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Rooms ─────────────────────────────────────────────────────────────────────

@owner_bp.route('/pgs/<int:pg_id>/rooms', methods=['POST'])
@jwt_required()
def add_room(pg_id):
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    data = request.get_json() or {}

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        # Verify ownership
        cursor.execute("SELECT id FROM pgs WHERE id=%s AND owner_id=%s", (pg_id, oid))
        if not cursor.fetchone():
            return jsonify({"success": False, "data": None, "message": "PG not found"}), 404

        required = ['room_number', 'capacity', 'rent']
        if not all(data.get(f) for f in required):
            return jsonify({"success": False, "data": None,
                            "message": "room_number, capacity, rent required"}), 400

        amenities = json.dumps(data.get('amenities', []))
        cursor.execute("""
            INSERT INTO rooms (pg_id, room_number, capacity, rent, amenities)
            VALUES (%s,%s,%s,%s,%s)
        """, (pg_id, data['room_number'], data['capacity'], data['rent'], amenities))
        conn.commit()
        return jsonify({"success": True, "data": {"id": cursor.lastrowid},
                        "message": "Room added"}), 201
    except Exception as e:
        print(f"Add room error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@owner_bp.route('/pgs/<int:pg_id>/rooms', methods=['GET'])
@jwt_required()
def list_rooms(pg_id):
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT id, room_number, capacity, occupied, rent, status, amenities
            FROM rooms WHERE pg_id=%s ORDER BY room_number
        """, (pg_id,))
        rooms = cursor.fetchall()
        for r in rooms:
            r['amenities'] = json.loads(r['amenities']) if r.get('amenities') else []
        return jsonify({"success": True, "data": rooms, "message": "Rooms fetched"}), 200
    except Exception as e:
        print(f"List rooms error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Bookings ──────────────────────────────────────────────────────────────────

@owner_bp.route('/bookings', methods=['GET'])
@jwt_required()
def list_bookings():
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT b.id, b.status, b.applied_at, b.move_in_date,
                   u.name AS student_name, u.email AS student_email,
                   p.name AS pg_name, r.room_number, r.rent
            FROM bookings b
            JOIN users u ON u.id = b.student_id
            JOIN pgs p ON p.id = b.pg_id
            JOIN rooms r ON r.id = b.room_id
            WHERE p.owner_id = %s
            ORDER BY b.applied_at DESC
        """, (oid,))
        bookings = cursor.fetchall()
        for b in bookings:
            b['applied_at'] = str(b['applied_at'])
            if b.get('move_in_date'):
                b['move_in_date'] = str(b['move_in_date'])
        return jsonify({"success": True, "data": bookings, "message": "Bookings fetched"}), 200
    except Exception as e:
        print(f"List bookings error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@owner_bp.route('/bookings/<int:booking_id>', methods=['PUT'])
@jwt_required()
def update_booking(booking_id):
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    data = request.get_json() or {}
    action = data.get('action')  # 'approve' or 'reject'

    if action not in ['approve', 'reject']:
        return jsonify({"success": False, "data": None,
                        "message": "Action must be 'approve' or 'reject'"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        # Verify owner owns the PG for this booking
        cursor.execute("""
            SELECT b.id, b.room_id, b.status FROM bookings b
            JOIN pgs p ON p.id = b.pg_id
            WHERE b.id=%s AND p.owner_id=%s
        """, (booking_id, oid))
        booking = cursor.fetchone()
        if not booking:
            return jsonify({"success": False, "data": None, "message": "Booking not found"}), 404

        if booking['status'] != 'pending':
            return jsonify({"success": False, "data": None,
                            "message": "Booking already processed"}), 409

        if action == 'approve':
            # Check room capacity and current occupancy
            cursor.execute(
                "SELECT capacity, occupied FROM rooms WHERE id=%s", (booking['room_id'],))
            room = cursor.fetchone()
            if not room:
                return jsonify({"success": False, "data": None, "message": "Room not found"}), 404
            if room['occupied'] >= room['capacity']:
                return jsonify({"success": False, "data": None, "message": "Room is already full"}), 409

            cursor.execute("""
                UPDATE bookings SET status='approved', approved_at=NOW()
                WHERE id=%s
            """, (booking_id,))
            # Increment occupied count for the room
            cursor.execute(
                "UPDATE rooms SET occupied=occupied+1 WHERE id=%s", (booking['room_id'],))
            # Mark room as occupied if full
            cursor.execute("""
                UPDATE rooms SET status='occupied'
                WHERE id=%s AND occupied >= capacity
            """, (booking['room_id'],))
            # Create first month's payment record
            cursor.execute("""
                INSERT INTO payments (booking_id, student_id, amount, month, year)
                SELECT %s, b.student_id, r.rent, MONTH(NOW()), YEAR(NOW())
                FROM bookings b JOIN rooms r ON r.id = b.room_id
                WHERE b.id=%s
            """, (booking_id, booking_id))
        else:
            cursor.execute("UPDATE bookings SET status='rejected' WHERE id=%s", (booking_id,))

        conn.commit()
        return jsonify({"success": True, "data": None,
                        "message": f"Booking {action}d"}), 200
    except Exception as e:
        print(f"Update booking error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Payments overview ─────────────────────────────────────────────────────────

@owner_bp.route('/payments', methods=['GET'])
@jwt_required()
def get_payments():
    identity = get_jwt()
    _, err = require_owner(identity)
    if err:
        return err

    oid = identity['id']
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("""
            SELECT py.id, py.amount, py.month, py.year, py.status,
                   py.receipt_number, py.paid_at,
                   u.name AS student_name,
                   p.name AS pg_name, r.room_number
            FROM payments py
            JOIN bookings b ON b.id = py.booking_id
            JOIN users u ON u.id = py.student_id
            JOIN pgs p ON p.id = b.pg_id
            JOIN rooms r ON r.id = b.room_id
            WHERE p.owner_id = %s
            ORDER BY py.year DESC, py.month DESC, py.id DESC
        """, (oid,))
        payments = cursor.fetchall()
        for py in payments:
            if py.get('paid_at'):
                py['paid_at'] = str(py['paid_at'])
        return jsonify({"success": True, "data": payments, "message": "Payments fetched"}), 200
    except Exception as e:
        print(f"Owner payments error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()
