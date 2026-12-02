import os
from datetime import timedelta, timezone
from flask import Flask, render_template, redirect, url_for, session, request, send_file
from app.database import db

def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder='templates',
        static_folder='../static'
    )

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    data_dir = os.path.join(base_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)
    db_path = os.path.join(data_dir, 'app.db').replace('\\', '/')

    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'smartgrade-secret-key-2026-v2-robust'),
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{db_path}',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=500 * 1024 * 1024, # 500 MB max upload for bulk PDF/ZIP packages
        UPLOAD_FOLDER=os.path.join(base_dir, 'data', 'uploads'),
        INSTITUTIONAL_AUTH_KEY=os.environ.get('INSTITUTIONAL_AUTH_KEY', 'INSTSECURE@2026')
    )

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    # Jinja filter: convert UTC datetime to IST for display
    IST = timezone(timedelta(hours=5, minutes=30))

    @app.template_filter('to_ist')
    def to_ist_filter(dt):
        """Convert a naive UTC datetime to IST string."""
        if dt is None:
            return ''
        ist_dt = dt.replace(tzinfo=timezone.utc).astimezone(IST)
        return ist_dt.strftime('%d %B %Y, %I:%M %p')

    # Register blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.teacher_routes import teacher_bp
    from app.routes.student_routes import student_bp

    # Register auth blueprint directly at root so /login, /logout, etc. work
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(student_bp, url_prefix='/student')

    # Top-Level Informational and Navigation Routes matching original UI
    @app.route('/')
    @app.route('/home')
    def home():
        return render_template('home.html')

    @app.route('/about')
    def about():
        return render_template('about.html')

    @app.route('/support')
    def support():
        return render_template('support.html')

    @app.route('/settings')
    def settings():
        return render_template('settings.html')

    @app.route('/toggle-theme')
    @app.route('/toggle_theme')
    def toggle_theme():
        current = session.get('theme', 'light')
        session['theme'] = 'dark' if current == 'light' else 'light'
        next_page = request.args.get('next') or url_for('home')
        return redirect(next_page)

    @app.route('/download-zip')
    def download_zip():
        zip_path = os.path.join(base_dir, 'SmartGrade_AI_Evaluation_System.zip')
        if os.path.exists(zip_path):
            return send_file(zip_path, as_attachment=True, download_name='SmartGrade_AI_Evaluation_System.zip')
        return "Zip file not found.", 404

    return app
