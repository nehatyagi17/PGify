from flask import Flask, jsonify, render_template, request
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS

from config import Config

# Initialize Flask extensions as module-level singletons
# so routes can import them without circular imports
jwt = JWTManager()
bcrypt = Bcrypt()
cors = CORS()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Bind extensions to the app instance
    jwt.init_app(app)
    bcrypt.init_app(app)
    cors.init_app(app, supports_credentials=True)

    # Register error handlers before blueprints so they apply globally
    register_error_handlers(app)

    # --- API Blueprints ---
    from routes.auth import auth_bp
    from routes.student import student_bp
    from routes.owner import owner_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(student_bp, url_prefix='/api/student')
    app.register_blueprint(owner_bp, url_prefix='/api/owner')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')

    # --- Page Routes (HTML) ---
    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/login')
    def login_page():
        return render_template('login.html')

    @app.route('/register')
    def register_page():
        return render_template('register.html')

    # Student pages
    @app.route('/student/dashboard')
    def student_dashboard():
        return render_template('student/dashboard.html')

    @app.route('/student/search')
    def student_search():
        return render_template('student/search.html')

    @app.route('/student/booking')
    def student_booking():
        return render_template('student/booking.html')

    @app.route('/student/complaints')
    def student_complaints():
        return render_template('student/complaints.html')

    @app.route('/student/profile')
    def student_profile():
        return render_template('student/profile.html')

    # Owner pages
    @app.route('/owner/dashboard')
    def owner_dashboard():
        return render_template('owner/dashboard.html')

    @app.route('/owner/pgs')
    def owner_pgs():
        return render_template('owner/my_pgs.html')

    @app.route('/owner/add-pg')
    def owner_add_pg():
        return render_template('owner/add_pg.html')

    @app.route('/owner/rooms')
    def owner_rooms():
        return render_template('owner/rooms.html')

    @app.route('/owner/payments')
    def owner_payments():
        return render_template('owner/payments.html')

    # Admin pages
    @app.route('/admin/dashboard')
    def admin_dashboard():
        return render_template('admin/dashboard.html')

    @app.route('/admin/users')
    def admin_users():
        return render_template('admin/users.html')

    @app.route('/admin/pgs')
    def admin_pgs():
        return render_template('admin/pgs.html')

    @app.route('/admin/complaints')
    def admin_complaints():
        return render_template('admin/complaints.html')

    return app


def register_error_handlers(app):
    """Return JSON for API requests, HTML for browser navigation."""

    def is_api_request():
        # Heuristic: API calls are under /api/ or Accept JSON explicitly
        return request.path.startswith('/api/') or \
               request.accept_mimetypes.best == 'application/json'

    @app.errorhandler(404)
    def not_found(e):
        if is_api_request():
            return jsonify({"success": False, "data": None, "message": "Resource not found"}), 404
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        if is_api_request():
            return jsonify({"success": False, "data": None, "message": "Access forbidden"}), 403
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def internal_error(e):
        if is_api_request():
            return jsonify({"success": False, "data": None, "message": "Internal server error"}), 500
        return render_template('errors/500.html'), 500


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
