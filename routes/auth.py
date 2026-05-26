from flask import Blueprint, request, jsonify, make_response
from flask_jwt_extended import create_access_token, jwt_required, get_jwt, set_access_cookies, unset_jwt_cookies
from models.db import get_db_connection, get_cursor
from app import bcrypt

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "data": None, "message": "Invalid payload"}), 400
        
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role')
    phone = data.get('phone')
    gender = data.get('gender')
    
    if not all([name, email, password, role]):
        return jsonify({"success": False, "data": None, "message": "Missing required fields"}), 400
        
    if role not in ['student', 'owner', 'admin']:
        return jsonify({"success": False, "data": None, "message": "Invalid role"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "Database connection error"}), 500
        
    cursor = get_cursor(conn)
    try:
        # Check if email exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            return jsonify({"success": False, "data": None, "message": "Email already exists"}), 409
            
        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
        
        insert_query = """
            INSERT INTO users (name, email, password_hash, role, phone, gender) 
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(insert_query, (name, email, hashed_pw, role, phone, gender))
        conn.commit()
        return jsonify({"success": True, "data": None, "message": "Registered successfully"}), 201
    except Exception as e:
        print(f"Register error: {e}")
        return jsonify({"success": False, "data": None, "message": "Internal server error"}), 500
    finally:
        cursor.close()
        conn.close()

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "data": None, "message": "Invalid payload"}), 400
        
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"success": False, "data": None, "message": "Email and password required"}), 400
        
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "data": None, "message": "Database error"}), 500
        
    cursor = get_cursor(conn)
    try:
        cursor.execute("SELECT id, name, role, email, password_hash FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        
        if not user or not bcrypt.check_password_hash(user['password_hash'], password):
            return jsonify({"success": False, "data": None, "message": "Invalid credentials"}), 401
            
        # Create JWT identity
        identity = str(user['id'])
        additional_claims = {
            "id": user['id'],
            "name": user['name'],
            "role": user['role'],
            "email": user['email']
        }
        
        access_token = create_access_token(identity=identity, additional_claims=additional_claims)
        
        resp_data = {"success": True, "data": {"role": user['role']}, "message": "Login successful"}
        response = make_response(jsonify(resp_data))
        
        # Set JWT in httpOnly cookie
        set_access_cookies(response, access_token)
        
        return response, 200
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({"success": False, "data": None, "message": "Internal server error"}), 500
    finally:
        cursor.close()
        conn.close()

@auth_bp.route('/logout', methods=['POST'])
def logout():
    response = jsonify({"success": True, "data": None, "message": "Logged out"})
    unset_jwt_cookies(response)
    return response, 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    from flask_jwt_extended import get_jwt
    current_user = get_jwt()
    return jsonify({"success": True, "data": current_user, "message": "User fetched"}), 200
