from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from app.database import db
from app.database.models import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
@auth_bp.route('/auth/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if request.args.get('role') != 'admin':
            return redirect(url_for('teacher.login', next=request.args.get('next')))
        return render_template('login.html')

    if request.method == 'POST':
        login_val = (request.form.get('username') or request.form.get('email') or '').strip().lower()
        password = request.form.get('password', '').strip()

        if not login_val or not password:
            flash('Invalid username or password. Please try again.', 'danger')
            return render_template('login.html', username=login_val, email=login_val)

        user = User.query.filter(
            (User.email == login_val) | (User.username == login_val)
        ).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Please contact the administrator.', 'danger')
                return render_template('login.html', username=login_val, email=login_val)

            if user.role == 'admin':
                entered_key = request.form.get('auth_key', '').strip()
                expected_key = current_app.config.get('INSTITUTIONAL_AUTH_KEY', 'INSTSECURE@2026')
                if entered_key != expected_key:
                    flash('Invalid Institutional Authorization Key. Access to Administrator Console is restricted.', 'danger')
                    return render_template('login.html', username=login_val, email=login_val)

            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            session['name'] = user.name
            session['email'] = user.email or f"{user.username}@college.edu"
            session['role'] = user.role

            flash(f'Welcome back, {user.name}!', 'success')
            next_url = request.args.get('next')
            if next_url:
                return redirect(next_url)

            if user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif user.role == 'teacher':
                return redirect(url_for('teacher.dashboard'))
            elif user.role == 'student':
                return redirect(url_for('student.lookup'))
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')
            return render_template('login.html', username=login_val, email=login_val)

    return render_template('login.html')

@auth_bp.route('/logout', methods=['GET', 'POST'])
@auth_bp.route('/auth/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
@auth_bp.route('/auth/register', methods=['GET', 'POST'])
def register():
    flash('Public self-registration is disabled. Faculty accounts are provisioned exclusively by the Administrator.', 'info')
    return redirect(url_for('teacher.login'))

@auth_bp.route('/reset-password', methods=['GET', 'POST'])
@auth_bp.route('/auth/reset-password', methods=['GET', 'POST'])
@auth_bp.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not email or not new_password:
            flash('Please provide your email and new password.', 'danger')
            return render_template('reset_password.html', email=email)

        if new_password != confirm_password:
            flash('New passwords do not match.', 'danger')
            return render_template('reset_password.html', email=email)

        user = User.query.filter((User.email == email) | (User.username == email)).first()
        if not user:
            flash('No account found with this email.', 'warning')
            return render_template('reset_password.html', email=email)

        user.set_password(new_password)
        db.session.commit()
        flash('Password updated successfully. Please sign in with your new password.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('reset_password.html')

@auth_bp.route('/delete-account', methods=['GET', 'POST'])
@auth_bp.route('/auth/delete-account', methods=['GET', 'POST'])
@auth_bp.route('/delete_account', methods=['GET', 'POST'])
def delete_account():
    user_id = session.get('user_id')
    if not user_id:
        flash('Please log in first.', 'warning')
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        confirm_text = request.form.get('confirm_text', '').strip()
        if confirm_text != 'DELETE':
            flash('Please type "DELETE" exactly to confirm account removal.', 'danger')
            return render_template('delete_account.html')

        user = User.query.get(user_id)
        if user:
            db.session.delete(user)
            db.session.commit()
            session.clear()
            flash('Your account has been permanently removed.', 'info')
            return redirect(url_for('home'))

    return render_template('delete_account.html')
