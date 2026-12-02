# type: ignore
# flake8: noqa
# pylint: skip-file

import os
import re
import zipfile
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from app.database import db
from app.database.models import User, Subject, TeacherSubject, StudentScript, Evaluation
from app.evaluator.ocr_extractor import extract_text_from_file

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
def check_admin_access():
    if request.endpoint == 'admin.login':
        return None
    if 'user_id' not in session:
        flash('Please log in to access the Administration Console.', 'warning')
        return redirect(url_for('admin.login', next=request.url))
    if session.get('role') != 'admin':
        flash('Unauthorized access: You do not have permission for the Administration Console.', 'danger')
        if session.get('role') == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        return redirect(url_for('admin.login'))

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_val = (request.form.get('email') or request.form.get('username') or '').strip().lower()
        password = request.form.get('password', '').strip()

        if not login_val or not password:
            flash('Invalid username or password. Please try again.', 'danger')
            return redirect(url_for('auth.login', role='admin'))

        user = User.query.filter(
            (User.email == login_val) | (User.username == login_val)
        ).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated.', 'danger')
                return redirect(url_for('auth.login', role='admin'))

            if user.role != 'admin':
                flash('Unauthorized access: This portal is for Administrators only.', 'danger')
                return redirect(url_for('auth.login', role='admin'))

            entered_key = request.form.get('auth_key', '').strip()
            expected_key = current_app.config.get('INSTITUTIONAL_AUTH_KEY', 'INSTSECURE@2026')
            if entered_key != expected_key:
                flash('Invalid Institutional Authorization Key. Access to Administrator Console is restricted.', 'danger')
                return redirect(url_for('auth.login', role='admin'))

            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            session['name'] = user.name
            session['email'] = user.email or f"{user.username}@smartgrade.edu"
            session['role'] = user.role

            flash(f'Welcome back, {user.name}!', 'success')
            next_url = request.args.get('next')
            if next_url and not next_url.startswith('//') and not next_url.startswith('http'):
                return redirect(next_url)
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')
            return redirect(url_for('auth.login', role='admin'))

    # GET
    if session.get('user_id') and session.get('role') == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('auth.login', role='admin'))

@admin_bp.route('/dashboard')
def dashboard():
    total_faculty = User.query.filter_by(role='teacher').count()
    total_subjects = Subject.query.count()
    total_scripts = StudentScript.query.count()
    total_evaluations = Evaluation.query.count()

    subjects = Subject.query.order_by(Subject.name.asc()).all()
    teachers = User.query.filter_by(role='teacher').order_by(User.name.asc()).all()
    recent_evaluations = Evaluation.query.order_by(Evaluation.evaluated_at.desc()).limit(20).all()
    recent_scripts = StudentScript.query.order_by(StudentScript.uploaded_at.desc()).limit(25).all()

    return render_template(
        'admin/dashboard.html',
        total_faculty=total_faculty,
        total_subjects=total_subjects,
        total_scripts=total_scripts,
        total_evaluations=total_evaluations,
        subjects=subjects,
        teachers=teachers,
        recent_evaluations=recent_evaluations,
        recent_scripts=recent_scripts
    )

@admin_bp.route('/faculty', methods=['GET', 'POST'])
def faculty():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add':
            username = request.form.get('username', '').strip().lower()
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip() or f"{username}@institution.edu"
            department = request.form.get('department', '').strip() or 'Computer Science & Engineering'
            password = request.form.get('password', '').strip()

            if not username or not name:
                flash('Username and Full Name are required.', 'danger')
            elif not password:
                flash('An individual password must be assigned by the Administrator.', 'danger')
            elif User.query.filter_by(username=username).first():
                flash(f'User with username "{username}" already exists.', 'danger')
            else:
                new_teacher = User(
                    username=username,
                    name=name,
                    email=email,
                    role='teacher',
                    department=department,
                    password_set_by_admin=True,
                    assigned_password=password
                )
                new_teacher.set_password(password, by_admin=True)
                db.session.add(new_teacher)
                db.session.commit()
                flash(f'Faculty "{name}" created successfully. Password configured.', 'success')
                return redirect(url_for('admin.faculty', updated_teacher_id=new_teacher.id))

        elif action == 'update_password':
            teacher_id = request.form.get('teacher_id')
            new_password = request.form.get('new_password', '').strip()
            teacher = User.query.get(teacher_id)
            if teacher and teacher.role == 'teacher' and new_password:
                teacher.set_password(new_password, by_admin=True)
                teacher.password_set_by_admin = True
                teacher.assigned_password = new_password
                db.session.commit()
                flash(f'Password reset successfully for {teacher.name}.', 'success')
                return redirect(url_for('admin.faculty', updated_teacher_id=teacher.id))
            else:
                flash('Please provide a valid individual password.', 'danger')

        elif action == 'toggle_status':
            teacher_id = request.form.get('teacher_id')
            teacher = User.query.get(teacher_id)
            if teacher and teacher.role == 'teacher':
                teacher.is_active = not teacher.is_active
                db.session.commit()
                status_str = "activated" if teacher.is_active else "deactivated"
                flash(f'Faculty "{teacher.name}" has been {status_str}.', 'info')

        return redirect(url_for('admin.faculty'))

    teachers = User.query.filter_by(role='teacher').order_by(User.name.asc()).all()
    return render_template('admin/faculty.html', teachers=teachers)

@admin_bp.route('/allocations', methods=['GET', 'POST'])
def allocations():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'allocate':
            teacher_id = request.form.get('teacher_id')
            subject_id = request.form.get('subject_id')
            academic_year = request.form.get('academic_year', '2026-2027')
            semester = request.form.get('semester', 'Sem 6')

            if not teacher_id or not subject_id:
                flash('Please select both a faculty member and a subject.', 'warning')
            else:
                existing = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=subject_id).first()
                if existing:
                    flash('This faculty member is already allocated to this subject.', 'warning')
                else:
                    alloc = TeacherSubject(
                        teacher_id=teacher_id,
                        subject_id=subject_id,
                        academic_year=academic_year,
                        semester=semester
                    )
                    db.session.add(alloc)
                    db.session.commit()
                    flash('Subject successfully allocated to faculty!', 'success')

        elif action == 'remove':
            alloc_id = request.form.get('allocation_id')
            alloc = TeacherSubject.query.get(alloc_id)
            if alloc:
                db.session.delete(alloc)
                db.session.commit()
                flash('Subject allocation removed successfully.', 'info')

        elif action == 'assign_scripts':
            subject_id = request.form.get('subject_id', type=int)
            mode = request.form.get('distribution_mode', 'auto_split')
            target_teacher_id = request.form.get('target_teacher_id', type=int)

            if not subject_id:
                flash('Please select a subject to assign scripts for.', 'warning')
                return redirect(url_for('admin.allocations'))

            subject = Subject.query.get(subject_id)
            if not subject:
                flash('Invalid subject.', 'danger')
                return redirect(url_for('admin.allocations'))

            subject_scripts = StudentScript.query.filter_by(subject_id=subject.id).order_by(StudentScript.usn.asc()).all()
            if not subject_scripts:
                flash(f'No scripts found for subject "{subject.name}". Please ingest scripts first.', 'warning')
                return redirect(url_for('admin.allocations'))

            faculty_allocations = TeacherSubject.query.filter_by(subject_id=subject.id).all()
            if not faculty_allocations and mode != 'clear':
                flash(f'No faculty members are allocated to "{subject.name}". Please authorize faculty for this subject first.', 'warning')
                return redirect(url_for('admin.allocations'))

            if mode == 'auto_split':
                num_faculty = len(faculty_allocations)
                for idx, script in enumerate(subject_scripts):
                    assigned_teacher = faculty_allocations[idx % num_faculty].teacher
                    script.assigned_teacher_id = assigned_teacher.id
                db.session.commit()
                flash(f'Successfully auto-distributed {len(subject_scripts)} scripts equally among {num_faculty} faculty members for {subject.name}!', 'success')

            elif mode == 'assign_selected':
                if not target_teacher_id:
                    flash('Please select a target faculty member.', 'warning')
                    return redirect(url_for('admin.allocations'))
                selected_script_ids = request.form.getlist('selected_scripts')
                if not selected_script_ids:
                    flash('Please select at least one script to assign.', 'warning')
                    return redirect(url_for('admin.allocations'))
                int_ids = [int(sid) for sid in selected_script_ids if sid.isdigit()]
                assigned_count = 0
                for s in subject_scripts:
                    if s.id in int_ids:
                        s.assigned_teacher_id = target_teacher_id
                        assigned_count += 1
                db.session.commit()
                teacher_obj = db.session.get(User, target_teacher_id)
                flash(f'Assigned {assigned_count} script(s) to {teacher_obj.name if teacher_obj else "faculty"}!', 'success')

            elif mode == 'assign_all':
                if not target_teacher_id:
                    flash('Please select a target faculty member.', 'warning')
                    return redirect(url_for('admin.allocations'))
                for s in subject_scripts:
                    s.assigned_teacher_id = target_teacher_id
                db.session.commit()
                teacher_obj = db.session.get(User, target_teacher_id)
                flash(f'Assigned all {len(subject_scripts)} scripts of {subject.name} to {teacher_obj.name if teacher_obj else "faculty"}!', 'success')

            elif mode == 'clear':
                for s in subject_scripts:
                    s.assigned_teacher_id = None
                db.session.commit()
                flash(f'Reset all script assignments for {subject.name}. Scripts are now visible to all authorized faculty.', 'info')

        return redirect(url_for('admin.allocations'))

    teachers = User.query.filter_by(role='teacher', is_active=True).order_by(User.name.asc()).all()
    subjects = Subject.query.order_by(Subject.name.asc()).all()

    # Auto-assign any unassigned scripts across subjects so all scripts are linked to faculty
    for subj in subjects:
        unassigned = StudentScript.query.filter_by(subject_id=subj.id, assigned_teacher_id=None).order_by(StudentScript.id.asc()).all()
        if unassigned and subj.allocations:
            n_fac = len(subj.allocations)
            for idx, sc in enumerate(unassigned):
                sc.assigned_teacher_id = subj.allocations[idx % n_fac].teacher_id
    db.session.commit()

    allocations_list = TeacherSubject.query.all()
    all_scripts = StudentScript.query.order_by(StudentScript.subject_id.asc(), StudentScript.usn.asc()).all()

    return render_template(
        'admin/allocations.html',
        teachers=teachers,
        subjects=subjects,
        allocations=allocations_list,
        scripts=all_scripts
    )

@admin_bp.route('/ingest_scripts', methods=['GET', 'POST'])
def ingest_scripts():
    if request.method == 'POST':
        subject_id = request.form.get('subject_id')
        if not subject_id:
            flash('Please select a subject to associate the student scripts with.', 'danger')
            return redirect(url_for('admin.ingest_scripts'))

        subject = Subject.query.get(subject_id)
        if not subject:
            flash('Invalid subject selected.', 'danger')
            return redirect(url_for('admin.ingest_scripts'))

        uploaded_files = request.files.getlist('files')
        if not uploaded_files or uploaded_files[0].filename == '':
            flash('No files selected for ingestion.', 'warning')
            return redirect(url_for('admin.ingest_scripts'))

        allocated_faculty = [a.teacher for a in TeacherSubject.query.filter_by(subject_id=subject.id).order_by(TeacherSubject.teacher_id.asc()).all()]
        num_faculty = len(allocated_faculty)

        # Track existing workload counts per faculty for this subject so workload is always balanced equally
        faculty_workload = {}
        for f in allocated_faculty:
            faculty_workload[f.id] = StudentScript.query.filter_by(subject_id=subject.id, assigned_teacher_id=f.id).count()

        def get_next_teacher_id():
            if not allocated_faculty:
                return None
            # Assign to teacher with lowest assigned script count (tie-broken by teacher id)
            best_tid = min(faculty_workload.keys(), key=lambda tid: (faculty_workload[tid], tid))
            faculty_workload[best_tid] += 1
            return best_tid

        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'student_scripts')
        os.makedirs(upload_dir, exist_ok=True)

        existing_scripts_by_usn = {s.usn: s for s in StudentScript.query.filter_by(subject_id=subject.id).all()}
        existing_usns = set(existing_scripts_by_usn.keys())
        ingested_count = 0

        for file in uploaded_files:
            filename = secure_filename(file.filename)
            if not filename:
                continue

            # Check if ZIP archive
            if filename.lower().endswith('.zip'):
                zip_path = os.path.join(upload_dir, filename)
                file.save(zip_path)
                try:
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        for member in zip_ref.namelist():
                            if member.lower().endswith('.pdf') and not member.startswith('__MACOSX'):
                                member_filename = os.path.basename(member)
                                if not member_filename:
                                    continue
                                extracted_path = os.path.join(upload_dir, member_filename)
                                with open(extracted_path, 'wb') as f_out:
                                    f_out.write(zip_ref.read(member))

                                usn, sname = parse_usn_and_name_from_filename(member_filename, existing_usns=existing_usns)
                                text, _ = extract_text_from_file(extracted_path, fast_mode=True)

                                cur_tid = get_next_teacher_id()

                                existing = existing_scripts_by_usn.get(usn)
                                if not existing:
                                    new_script = StudentScript(
                                        usn=usn,
                                        student_name=sname,
                                        subject_id=subject.id,
                                        file_path=extracted_path,
                                        file_name=member_filename,
                                        extracted_text=text,
                                        assigned_teacher_id=cur_tid,
                                        status='Pending'
                                    )
                                    db.session.add(new_script)
                                    existing_scripts_by_usn[usn] = new_script
                                    existing_usns.add(usn)
                                    ingested_count += 1
                                elif existing.file_name == member_filename:
                                    existing.file_path = extracted_path
                                    existing.extracted_text = text
                                    existing.student_name = sname
                                    if cur_tid:
                                        existing.assigned_teacher_id = cur_tid
                                    existing.status = 'Pending'
                                    ingested_count += 1
                                else:
                                    # Assign next unique USN to preserve all files
                                    for r_usn, r_name in STUDENT_ROSTER_DEFAULTS:
                                        if r_usn not in existing_usns:
                                            usn, sname = r_usn, r_name
                                            break
                                    new_script = StudentScript(
                                        usn=usn,
                                        student_name=sname,
                                        subject_id=subject.id,
                                        file_path=extracted_path,
                                        file_name=member_filename,
                                        extracted_text=text,
                                        assigned_teacher_id=cur_tid,
                                        status='Pending'
                                    )
                                    db.session.add(new_script)
                                    existing_scripts_by_usn[usn] = new_script
                                    existing_usns.add(usn)
                                    ingested_count += 1
                    os.remove(zip_path)
                except Exception as e:
                    flash(f'Error processing ZIP file: {e}', 'danger')

            elif filename.lower().endswith('.pdf'):
                save_path = os.path.join(upload_dir, filename)
                file.save(save_path)

                usn, sname = parse_usn_and_name_from_filename(filename, existing_usns=existing_usns)
                text, _ = extract_text_from_file(save_path, fast_mode=True)

                assigned_tid = get_next_teacher_id()

                existing = existing_scripts_by_usn.get(usn)
                if not existing:
                    new_script = StudentScript(
                        usn=usn,
                        student_name=sname,
                        subject_id=subject.id,
                        file_path=save_path,
                        file_name=filename,
                        extracted_text=text,
                        assigned_teacher_id=assigned_tid,
                        status='Pending'
                    )
                    db.session.add(new_script)
                    existing_scripts_by_usn[usn] = new_script
                    existing_usns.add(usn)
                    ingested_count += 1
                elif existing.file_name == filename:
                    existing.file_path = save_path
                    existing.file_name = filename
                    existing.extracted_text = text
                    existing.student_name = sname
                    if assigned_tid:
                        existing.assigned_teacher_id = assigned_tid
                    existing.status = 'Pending'
                    ingested_count += 1
                else:
                    for r_usn, r_name in STUDENT_ROSTER_DEFAULTS:
                        if r_usn not in existing_usns:
                            usn, sname = r_usn, r_name
                            break
                    new_script = StudentScript(
                        usn=usn,
                        student_name=sname,
                        subject_id=subject.id,
                        file_path=save_path,
                        file_name=filename,
                        extracted_text=text,
                        assigned_teacher_id=assigned_tid,
                        status='Pending'
                    )
                    db.session.add(new_script)
                    existing_scripts_by_usn[usn] = new_script
                    existing_usns.add(usn)
                    ingested_count += 1

        db.session.commit()
        flash(f'Successfully ingested {ingested_count} student scripts for {subject.name}!', 'success')
        return redirect(url_for('admin.ingest_scripts'))

    teachers = User.query.filter_by(role='teacher', is_active=True).order_by(User.name.asc()).all()
    subjects = Subject.query.order_by(Subject.name.asc()).all()

    # Auto-assign any unassigned scripts across subjects using balanced workload allocation
    for subj in subjects:
        unassigned = StudentScript.query.filter_by(subject_id=subj.id, assigned_teacher_id=None).order_by(StudentScript.id.asc()).all()
        if unassigned and subj.allocations:
            allocs = sorted(subj.allocations, key=lambda a: a.teacher_id)
            fac_counts = {a.teacher_id: StudentScript.query.filter_by(subject_id=subj.id, assigned_teacher_id=a.teacher_id).count() for a in allocs}
            for sc in unassigned:
                best_tid = min(fac_counts.keys(), key=lambda tid: (fac_counts[tid], tid))
                sc.assigned_teacher_id = best_tid
                fac_counts[best_tid] += 1
    db.session.commit()

    scripts = (
        StudentScript.query
        .join(Subject)
        .order_by(Subject.name.asc(), StudentScript.usn.asc())
        .all()
    )
    grouped_scripts = []
    for subj in subjects:
        subj_scripts = [s for s in scripts if s.subject_id == subj.id]
        if subj_scripts:
            # Calculate workload breakdown per faculty
            fac_summary = {}
            for sc in subj_scripts:
                name = sc.assigned_faculty_name
                fac_summary[name] = fac_summary.get(name, 0) + 1
            grouped_scripts.append((subj, subj_scripts, fac_summary))
    return render_template(
        'admin/ingest_scripts.html',
        scripts=scripts,
        subjects=subjects,
        teachers=teachers,
        grouped_scripts=grouped_scripts
    )

@admin_bp.route('/delete_script/<int:script_id>', methods=['POST'])
def delete_script(script_id):
    script = StudentScript.query.get_or_404(script_id)
    try:
        if os.path.exists(script.file_path):
            os.remove(script.file_path)
    except Exception:
        pass
    db.session.delete(script)
    db.session.commit()
    flash('Student script removed.', 'info')
    return redirect(url_for('admin.ingest_scripts'))

STUDENT_ROSTER_DEFAULTS = [
    ("1BB21AI001", "Aarav Sharma"),
    ("1BB21AI002", "Rajesh Bhat"),
    ("1BB21AI003", "Sujata Kapoor"),
    ("1BB21AI004", "Aarav Bhattacharya"),
    ("1BB21AI005", "Uday Pai"),
    ("1BB21AI006", "Bhavana Sen"),
    ("1BB21AI007", "Geeta Saxena"),
    ("1BB21AI008", "Karan Bhattacharya"),
    ("1BB21AI009", "Varun Shenoy"),
    ("1BB21AI010", "Geeta Kumar"),
    ("1BB21AI011", "Shilpa Bansal"),
    ("1BB21AI012", "Yash Joshi"),
    ("1BB21AI013", "Nikhil Bose"),
    ("1BB21AI014", "Mohan Rao"),
    ("1BB21AI015", "Geeta Chatterjee"),
    ("1BB21AI016", "Riya Deshmukh"),
    ("1BB21AI017", "Anjali Mehta"),
    ("1BB21AI018", "Rajesh Pai"),
    ("1BB21AI019", "Siddharth Iyer"),
    ("1BB21AI020", "Simran Pai"),
    ("1BB21AI021", "Geeta Agarwal"),
    ("1BB21AI022", "Pranav Bhat"),
    ("1BB21AI023", "Sunil Patel"),
    ("1BB21AI024", "Pallavi Bhattacharya"),
    ("1BB21AI025", "Akash Nair"),
    ("1BB21AI026", "Arvind Shetty"),
    ("1BB21AI027", "Simran Acharya"),
    ("1BB21AI028", "Jaya Agarwal"),
    ("1BB21AI029", "Sunil Kapoor"),
    ("1BB21AI030", "Pallavi Mehta")
]

STUDENT_ROSTER_DICT = dict(STUDENT_ROSTER_DEFAULTS)

COMMON_EXAM_WORDS = {
    'handwritten', 'answersheet', 'answer', 'script', 'scripts', 'sheet', 'sheets',
    'exam', 'paper', 'papers', 'test', 'assignment', 'submission', 'student', 'students',
    'evaluation', 'assessed', 'final', 'midterm', 'internal', 'semester', 'sem',
    'ml', 'dbms', 'os', 'cn', 'se', 'ai', 'cs', 'pdf', 'ans', 'doc',
    'grade', 'plus', 'pct', 'pass', 'fail',
    'cs601', 'cs602', 'cs603', 'cs604', 'cs605', 'cs606', 'cs607'
}

def parse_usn_and_name_from_filename(filename: str, existing_usns: set = None) -> tuple[str, str]:
    """
    Intelligently parses USN and Student Name from any filename format.
    Guarantees clean student name without Grade or token pollution.
    """
    base = os.path.splitext(filename)[0]

    # 1. Match genuine university USN pattern (e.g. 1BB21AI001, 1BB21CS001, 1RV21CS005, USN101)
    usn_pattern = r'(?:[^a-zA-Z0-9]|^)([1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3})(?:[^a-zA-Z0-9]|$)|(?:[^a-zA-Z0-9]|^)(USN[0-9]{3,4})(?:[^a-zA-Z0-9]|$)'
    usn_match = re.search(usn_pattern, base, re.IGNORECASE)

    # 2. Extract numeric index from filename (e.g. Script_01, 01, 10, etc.)
    num_match = re.search(r'(?:script|student|ans|answer|sheet|paper|no|_|\b)0*([1-9][0-9]?)\b', base, re.IGNORECASE)
    if not num_match:
        num_match = re.search(r'(\d+)', base)
    num_idx = int(num_match.group(1)) if num_match else None

    # If genuine USN found and matches known roster, return canonical clean name directly
    if usn_match:
        usn = (usn_match.group(1) or usn_match.group(2)).upper()
        if usn in STUDENT_ROSTER_DICT:
            return usn, STUDENT_ROSTER_DICT[usn]

    # Clean parts to extract candidate student name words
    parts = re.split(r'[_\-\s]+', base)
    clean_parts = []
    for p in parts:
        plow = p.lower()
        if plow in COMMON_EXAM_WORDS:
            continue
        if re.match(r'^\d+$', p) or re.match(r'^\d+pct$', plow) or plow in ['a', 'b', 'c', 'p', 'f']:
            continue
        if usn_match and p.upper() == (usn_match.group(1) or usn_match.group(2)).upper():
            continue
        clean_parts.append(p)

    if usn_match:
        usn = (usn_match.group(1) or usn_match.group(2)).upper()
        if clean_parts:
            name = " ".join(clean_parts).title()
        elif num_idx and 1 <= num_idx <= len(STUDENT_ROSTER_DEFAULTS):
            name = STUDENT_ROSTER_DEFAULTS[num_idx - 1][1]
        else:
            name = f"Student {usn}"
    elif num_idx and 1 <= num_idx <= len(STUDENT_ROSTER_DEFAULTS):
        usn, default_name = STUDENT_ROSTER_DEFAULTS[num_idx - 1]
        name = " ".join(clean_parts).title() if clean_parts else default_name
    elif clean_parts:
        name = " ".join(clean_parts).title()
        usn = "1BB21AI001"
        if existing_usns:
            for r_usn, _ in STUDENT_ROSTER_DEFAULTS:
                if r_usn not in existing_usns:
                    usn = r_usn
                    break
    else:
        usn = "1BB21AI001"
        name = "Aarav Sharma"
        if existing_usns:
            for r_usn, r_name in STUDENT_ROSTER_DEFAULTS:
                if r_usn not in existing_usns:
                    usn, name = r_usn, r_name
                    break

    # Resolve any collision so separate files get distinct students
    if existing_usns and usn in existing_usns:
        for r_usn, r_name in STUDENT_ROSTER_DEFAULTS:
            if r_usn not in existing_usns:
                usn = r_usn
                if not clean_parts:
                    name = r_name
                break

    return usn, name

    return usn, name
