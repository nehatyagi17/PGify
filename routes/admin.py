"""
Admin blueprint — platform management routes.
All routes require JWT cookie with role='admin'.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from models.db import get_db_connection, get_cursor

admin_bp = Blueprint('admin', __name__)


def require_admin(identity):
    if identity.get('role') != 'admin':
        return None, (jsonify({"success": False, "data": None,
                               "message": "Access denied: admins only"}), 403)
    return identity, None


# ── Dashboard ─────────────────────────────────────────────────────────────────

@admin_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def dashboard():
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT COUNT(*) AS cnt FROM users")
        total_users = cursor.fetchone()['cnt']

        cursor.execute("SELECT COUNT(*) AS cnt FROM pgs")
        total_pgs = cursor.fetchone()['cnt']

        cursor.execute("SELECT COUNT(*) AS cnt FROM bookings")
        total_bookings = cursor.fetchone()['cnt']

        cursor.execute("SELECT COUNT(*) AS cnt FROM complaints WHERE status='open'")
        open_complaints = cursor.fetchone()['cnt']

        cursor.execute("SELECT COUNT(*) AS cnt FROM pgs WHERE is_approved=0")
        pending_approvals = cursor.fetchone()['cnt']

        # User growth last 6 months
        cursor.execute("""
            SELECT MONTH(created_at) AS month, YEAR(created_at) AS year, COUNT(*) AS count
            FROM users
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
            GROUP BY year, month
            ORDER BY year ASC, month ASC
        """)
        user_growth = cursor.fetchall()

        # Complaints by status
        cursor.execute("""
            SELECT status, COUNT(*) AS count FROM complaints GROUP BY status
        """)
        complaints_by_status = cursor.fetchall()

        data = {
            "total_users": total_users,
            "total_pgs": total_pgs,
            "total_bookings": total_bookings,
            "open_complaints": open_complaints,
            "pending_approvals": pending_approvals,
            "user_growth": user_growth,
            "complaints_by_status": complaints_by_status,
        }
        return jsonify({"success": True, "data": data, "message": "Dashboard loaded"}), 200
    except Exception as e:
        print(f"Admin dashboard error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Users ─────────────────────────────────────────────────────────────────────

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def list_users():
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    role_filter = request.args.get('role', '')
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        if role_filter and role_filter in ['student', 'owner', 'admin']:
            cursor.execute("""
                SELECT id, name, email, role, phone, gender, created_at
                FROM users WHERE role=%s ORDER BY created_at DESC
            """, (role_filter,))
        else:
            cursor.execute("""
                SELECT id, name, email, role, phone, gender, created_at
                FROM users ORDER BY created_at DESC
            """)
        users = cursor.fetchall()
        for u in users:
            u['created_at'] = str(u['created_at'])
        return jsonify({"success": True, "data": users, "message": "Users fetched"}), 200
    except Exception as e:
        print(f"List users error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── PG Management ─────────────────────────────────────────────────────────────

@admin_bp.route('/pgs', methods=['GET'])
@jwt_required()
def list_pgs():
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    # Filter by approval status: ?approved=false for pending queue
    approved_filter = request.args.get('approved', None)
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        if approved_filter == 'false':
            where = "WHERE p.is_approved = 0"
        elif approved_filter == 'true':
            where = "WHERE p.is_approved = 1"
        else:
            where = ""

        cursor.execute(f"""
            SELECT p.id, p.name, p.city, p.gender_allowed, p.rent_min, p.rent_max,
                   p.is_approved, p.rating, p.created_at,
                   u.name AS owner_name, u.email AS owner_email
            FROM pgs p
            JOIN users u ON u.id = p.owner_id
            {where}
            ORDER BY p.created_at DESC
        """)
        pgs = cursor.fetchall()
        for pg in pgs:
            pg['created_at'] = str(pg['created_at'])
            pg['is_approved'] = bool(pg['is_approved'])
        return jsonify({"success": True, "data": pgs, "message": "PGs fetched"}), 200
    except Exception as e:
        print(f"Admin list PGs error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@admin_bp.route('/pgs/<int:pg_id>/approve', methods=['PUT'])
@jwt_required()
def approve_pg(pg_id):
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT id FROM pgs WHERE id=%s", (pg_id,))
        if not cursor.fetchone():
            return jsonify({"success": False, "data": None, "message": "PG not found"}), 404
        cursor.execute("UPDATE pgs SET is_approved=1 WHERE id=%s", (pg_id,))
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "PG approved"}), 200
    except Exception as e:
        print(f"Approve PG error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@admin_bp.route('/pgs/<int:pg_id>/reject', methods=['PUT'])
@jwt_required()
def reject_pg(pg_id):
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT id FROM pgs WHERE id=%s", (pg_id,))
        if not cursor.fetchone():
            return jsonify({"success": False, "data": None, "message": "PG not found"}), 404
        # Soft-reject: delete the listing so owner can resubmit with fixes
        cursor.execute("DELETE FROM pgs WHERE id=%s", (pg_id,))
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "PG rejected and removed"}), 200
    except Exception as e:
        print(f"Reject PG error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


# ── Complaints ────────────────────────────────────────────────────────────────

@admin_bp.route('/complaints', methods=['GET'])
@jwt_required()
def list_complaints():
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    status_filter = request.args.get('status', '')
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        if status_filter in ['open', 'in_progress', 'resolved']:
            cursor.execute("""
                SELECT c.id, c.title, c.description, c.status, c.created_at, c.resolved_at,
                       u.name AS student_name, p.name AS pg_name
                FROM complaints c
                JOIN users u ON u.id = c.student_id
                JOIN pgs p ON p.id = c.pg_id
                WHERE c.status=%s
                ORDER BY c.created_at DESC
            """, (status_filter,))
        else:
            cursor.execute("""
                SELECT c.id, c.title, c.description, c.status, c.created_at, c.resolved_at,
                       u.name AS student_name, p.name AS pg_name
                FROM complaints c
                JOIN users u ON u.id = c.student_id
                JOIN pgs p ON p.id = c.pg_id
                ORDER BY c.created_at DESC
            """)
        complaints = cursor.fetchall()
        for comp in complaints:
            comp['created_at'] = str(comp['created_at'])
            if comp.get('resolved_at'):
                comp['resolved_at'] = str(comp['resolved_at'])
        return jsonify({"success": True, "data": complaints,
                        "message": "Complaints fetched"}), 200
    except Exception as e:
        print(f"Admin complaints error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()


@admin_bp.route('/complaints/<int:complaint_id>/resolve', methods=['PUT'])
@jwt_required()
def resolve_complaint(complaint_id):
    identity = get_jwt()
    _, err = require_admin(identity)
    if err:
        return err

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "DB error"}), 500

    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT id FROM complaints WHERE id=%s", (complaint_id,))
        if not cursor.fetchone():
            return jsonify({"success": False, "data": None,
                            "message": "Complaint not found"}), 404
        cursor.execute("""
            UPDATE complaints SET status='resolved', resolved_at=NOW()
            WHERE id=%s
        """, (complaint_id,))
        conn.commit()
        return jsonify({"success": True, "data": None,
                        "message": "Complaint resolved"}), 200
    except Exception as e:
        print(f"Resolve complaint error: {e}")
        return jsonify({"success": False, "data": None, "message": "Server error"}), 500
    finally:
        cursor.close()
        conn.close()
