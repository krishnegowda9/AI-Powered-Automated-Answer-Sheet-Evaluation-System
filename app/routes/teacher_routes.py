import os
import re
import zipfile
import io
import html
from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app, send_file
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from app.database import db
from app.database.models import User, Subject, TeacherSubject, StudentScript, Evaluation, QuestionPaper, ModelAnswer
from app.routes import login_required, role_required
from app.evaluator.pipeline import evaluate_student_script
from app.evaluator.ocr_extractor import extract_text_from_file
from app.evaluator.model_runner import compute_letter_grade
from app.routes.admin_routes import parse_usn_and_name_from_filename, STUDENT_ROSTER_DEFAULTS

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

@teacher_bp.before_request
def check_teacher_access():
    if request.endpoint == 'teacher.login':
        return None

    if 'user_id' not in session:
        flash('Please log in to access the Teacher Portal.', 'warning')
        return redirect(url_for('teacher.login', next=request.url))

    if session.get('role') != 'teacher':
        flash('Unauthorized access: You do not have permission for the Teacher Portal.', 'danger')
        if session.get('role') == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('teacher.login'))

@teacher_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_val = (request.form.get('email') or request.form.get('username') or '').strip().lower()
        password = request.form.get('password', '').strip()

        teachers = User.query.filter_by(role='teacher', is_active=True).order_by(User.name.asc()).all()

        if not login_val or not password:
            flash('Invalid username or password. Please try again.', 'danger')
            return render_template('teacher/login.html', username=login_val, teachers=teachers)

        user = User.query.filter(
            (User.email == login_val) | (User.username == login_val)
        ).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Please contact the administrator.', 'danger')
                return render_template('teacher/login.html', username=login_val, teachers=teachers)

            if user.role != 'teacher':
                if user.role == 'admin':
                    flash('Administrator login requires Institutional Authorization Key. Please sign in via the Administrator Portal.', 'warning')
                    return redirect(url_for('auth.login', role='admin'))
                else:
                    flash('Unauthorized access: This portal is strictly for Faculty members.', 'danger')
                    return render_template('teacher/login.html', username=login_val, teachers=teachers)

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
            return redirect(url_for('teacher.dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')
            return render_template('teacher/login.html', username=login_val, teachers=teachers)

    # GET request
    if session.get('user_id') and session.get('role') == 'teacher':
        return redirect(url_for('teacher.dashboard'))

    teachers = User.query.filter_by(role='teacher', is_active=True).order_by(User.name.asc()).all()
    return render_template('teacher/login.html', teachers=teachers)

@teacher_bp.route('/')
@teacher_bp.route('/dashboard')
def dashboard():
    teacher_id = session.get('user_id')
    teacher = db.session.get(User, teacher_id)

    # ACCESS ISOLATION: Retrieve ONLY authorized subjects allocated to this teacher
    allocations = TeacherSubject.query.filter_by(teacher_id=teacher_id).all()
    authorized_subjects = [alloc.subject for alloc in allocations]
    teacher_subjects = [s.name for s in authorized_subjects]

    req_subject = request.args.get('subject', '').strip()
    req_subject_id = request.args.get('subject_id', type=int)

    selected_subject = None
    if req_subject_id:
        for s in authorized_subjects:
            if s.id == req_subject_id:
                selected_subject = s
                break
        if not selected_subject and authorized_subjects:
            flash("Unauthorized access: You are not authorized to evaluate this subject.", "danger")
            selected_subject = authorized_subjects[0]
    elif req_subject:
        # Match subject name
        for s in authorized_subjects:
            if s.name.lower() == req_subject.lower() or s.code.lower() == req_subject.lower():
                selected_subject = s
                break
        if not selected_subject:
            flash(f'Unauthorized access: You are not authorized to evaluate "{req_subject}". Showing your allocated subject.', 'danger')
            if authorized_subjects:
                selected_subject = authorized_subjects[0]
    elif authorized_subjects:
        selected_subject = authorized_subjects[0]

    # Automatic Database Retrieval for selected subject
    student_scripts = []
    question_paper = None
    model_paper = None
    total_scripts = 0
    queued_count = 0
    completed_count = 0
    failed_count = 0
    avg_score = 0.0

    if selected_subject:
        # Auto-heal: Ensure any unassigned scripts for this subject are automatically assigned across authorized faculty
        all_subj_allocs = TeacherSubject.query.filter_by(subject_id=selected_subject.id).order_by(TeacherSubject.teacher_id.asc()).all()
        subj_faculty_ids = [a.teacher_id for a in all_subj_allocs]

        if subj_faculty_ids:
            unassigned_scripts = StudentScript.query.filter_by(
                subject_id=selected_subject.id,
                assigned_teacher_id=None
            ).order_by(StudentScript.id.asc()).all()

            if unassigned_scripts:
                fac_counts = {tid: StudentScript.query.filter_by(subject_id=selected_subject.id, assigned_teacher_id=tid).count() for tid in subj_faculty_ids}
                for script in unassigned_scripts:
                    best_tid = min(fac_counts.keys(), key=lambda tid: (fac_counts[tid], tid))
                    script.assigned_teacher_id = best_tid
                    fac_counts[best_tid] += 1
                db.session.commit()

        # Check if scripts have been allocated to faculty in this subject
        has_any_assignments = StudentScript.query.filter(
            StudentScript.subject_id == selected_subject.id,
            StudentScript.assigned_teacher_id.isnot(None)
        ).first() is not None

        if has_any_assignments:
            # Strict Faculty Workload Isolation: teacher only sees their own assigned scripts
            student_scripts = StudentScript.query.filter_by(
                subject_id=selected_subject.id,
                assigned_teacher_id=teacher_id
            ).order_by(StudentScript.usn.asc()).all()
        else:
            # Fallback only if no scripts have ever been assigned in this subject
            student_scripts = StudentScript.query.filter_by(
                subject_id=selected_subject.id
            ).order_by(StudentScript.usn.asc()).all()

        total_scripts = len(student_scripts)
        scores = []
        for s in student_scripts:
            if s.status in ('Failed', 'FAILED'):
                failed_count += 1
            elif s.status == 'Evaluated' or s.status == 'COMPLETED' or s.evaluations:
                completed_count += 1
                if s.score is not None:
                    scores.append(s.score)
            else:
                queued_count += 1

        if scores:
            avg_score = round(sum(scores) / len(scores), 1)

        subject_total_scripts = StudentScript.query.filter_by(subject_id=selected_subject.id).count()
        question_paper = QuestionPaper.query.filter_by(subject_id=selected_subject.id).order_by(QuestionPaper.uploaded_at.desc()).first()
        model_paper = ModelAnswer.query.filter_by(subject_id=selected_subject.id).order_by(ModelAnswer.uploaded_at.desc()).first()

    return render_template(
        'teacher/dashboard.html',
        teacher=teacher,
        authorized_subjects=authorized_subjects,
        teacher_subjects=teacher_subjects,
        subject=selected_subject.name if selected_subject else '',
        selected_subject=selected_subject,
        student_scripts=student_scripts,
        total_scripts=total_scripts,
        subject_total_scripts=subject_total_scripts if selected_subject else 0,
        queued_count=queued_count,
        pending_count=queued_count,
        processing_count=0,
        completed_count=completed_count,
        avg_score=avg_score,
        failed_count=failed_count,
        question_paper=question_paper,
        model_paper=model_paper,
        maximum_marks=question_paper.max_marks if question_paper and question_paper.max_marks else 50.0
    )

@teacher_bp.route('/upload/question-paper', methods=['POST'])
def upload_question_paper():
    teacher_id = session.get('user_id')
    subject_name = request.form.get('subject', '').strip()
    subj = Subject.query.filter((Subject.name == subject_name) | (Subject.code == subject_name)).first()
    if not subj:
        flash("Invalid subject specified.", "danger")
        return redirect(url_for('teacher.dashboard'))

    # Access isolation verification
    alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=subj.id).first()
    if not alloc:
        flash("Unauthorized subject operation.", "danger")
        return redirect(url_for('teacher.dashboard'))

    file = request.files.get('question_paper')
    if not file or file.filename == '':
        flash("Please select a Question Paper PDF file.", "warning")
        return redirect(url_for('teacher.dashboard', subject=subj.name))

    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'question_papers')
    os.makedirs(upload_dir, exist_ok=True)
    filename = secure_filename(file.filename)
    file_path = os.path.join(upload_dir, filename)
    file.save(file_path)

    extracted_text, _ = extract_text_from_file(file_path)

    # Automatically parse total marks from question paper text
    import re
    total_match = re.search(r'(?:Max(?:imum)?|Total)\s*Marks?\s*[:=-]?\s*(\d+)', extracted_text, re.I)
    if total_match:
        detected_marks = float(total_match.group(1))
    else:
        q_matches = re.findall(r'(?:Question|Q\.?|###\s*Question)\s*(\d+)[\s:]*\(?(\d+)\s*Marks?\)?', extracted_text, re.I)
        if q_matches:
            detected_marks = float(sum(float(q[1]) for q in q_matches))
        else:
            detected_marks = 50.0

    qp = QuestionPaper.query.filter_by(subject_id=subj.id).first()
    if not qp:
        qp = QuestionPaper(
            subject_id=subj.id,
            title=f"{subj.name} Question Paper",
            file_path=file_path,
            file_name=filename,
            extracted_text=extracted_text,
            max_marks=detected_marks,
            uploaded_by=teacher_id
        )
        db.session.add(qp)
    else:
        qp.file_path = file_path
        qp.file_name = filename
        qp.extracted_text = extracted_text
        qp.max_marks = detected_marks
        qp.uploaded_by = teacher_id
        qp.uploaded_at = datetime.utcnow()

    db.session.commit()
    flash(f'Question Paper "{filename}" uploaded and parsed successfully! (Exam Total: {int(detected_marks)} Marks)', 'success')
    return redirect(url_for('teacher.dashboard', subject=subj.name))

@teacher_bp.route('/upload/model-paper', methods=['POST'])
def upload_model_paper():
    teacher_id = session.get('user_id')
    subject_name = request.form.get('subject', '').strip()
    subj = Subject.query.filter((Subject.name == subject_name) | (Subject.code == subject_name)).first()
    if not subj:
        flash("Invalid subject specified.", "danger")
        return redirect(url_for('teacher.dashboard'))

    alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=subj.id).first()
    if not alloc:
        flash("Unauthorized subject operation.", "danger")
        return redirect(url_for('teacher.dashboard'))

    file = request.files.get('model_paper')
    if not file or file.filename == '':
        flash("Please select a Model Answer PDF file.", "warning")
        return redirect(url_for('teacher.dashboard', subject=subj.name))

    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'model_answers')
    os.makedirs(upload_dir, exist_ok=True)
    filename = secure_filename(file.filename)
    file_path = os.path.join(upload_dir, filename)
    file.save(file_path)

    extracted_text, _ = extract_text_from_file(file_path)

    ma = ModelAnswer.query.filter_by(subject_id=subj.id).first()
    if not ma:
        ma = ModelAnswer(
            subject_id=subj.id,
            title=f"{subj.name} Model Answer",
            file_path=file_path,
            file_name=filename,
            extracted_text=extracted_text,
            key_concepts="",
            uploaded_by=teacher_id
        )
        db.session.add(ma)
    else:
        ma.file_path = file_path
        ma.file_name = filename
        ma.extracted_text = extracted_text
        ma.uploaded_by = teacher_id
        ma.uploaded_at = datetime.utcnow()

    db.session.commit()
    flash(f'Model Answer "{filename}" uploaded and parsed successfully!', 'success')
    return redirect(url_for('teacher.dashboard', subject=subj.name))

@teacher_bp.route('/upload/student-scripts', methods=['POST'])
def upload_student_scripts():
    teacher_id = session.get('user_id')
    subject_name = request.form.get('subject', '').strip()
    subj = Subject.query.filter((Subject.name == subject_name) | (Subject.code == subject_name)).first()
    if not subj:
        flash("Invalid subject specified.", "danger")
        return redirect(url_for('teacher.dashboard'))

    alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=subj.id).first()
    if not alloc:
        flash("Unauthorized subject operation.", "danger")
        return redirect(url_for('teacher.dashboard'))

    files = request.files.getlist('student_scripts')
    if not files or files[0].filename == '':
        flash("Please select one or more PDF answer sheets or a ZIP archive to upload.", "warning")
        return redirect(url_for('teacher.dashboard', subject=subj.name))

    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'student_scripts')
    os.makedirs(upload_dir, exist_ok=True)
    added = 0

    existing_usns = set(s.usn for s in StudentScript.query.filter_by(subject_id=subj.id).all())

    # Build queue of (filename, file_path_on_disk)
    processed_files = []
    for file in files:
        fname = secure_filename(file.filename)
        if not fname:
            continue
        if fname.lower().endswith('.zip'):
            zip_save_path = os.path.join(upload_dir, fname)
            file.save(zip_save_path)
            try:
                with zipfile.ZipFile(zip_save_path, 'r') as zip_ref:
                    # Sort members so 01_... to 30_... interleaved order is preserved
                    members = sorted([m for m in zip_ref.namelist() if m.lower().endswith('.pdf') and not m.startswith('__MACOSX')])
                    for member in members:
                        member_fname = os.path.basename(member)
                        if not member_fname:
                            continue
                        extracted_path = os.path.join(upload_dir, member_fname)
                        with open(extracted_path, 'wb') as f_out:
                            f_out.write(zip_ref.read(member))
                        processed_files.append((member_fname, extracted_path))
            except Exception as e:
                current_app.logger.error(f"Error extracting ZIP {fname}: {e}")
        elif fname.lower().endswith('.pdf'):
            save_path = os.path.join(upload_dir, fname)
            file.save(save_path)
            processed_files.append((fname, save_path))

    for filename, save_path in processed_files:
        # Parse USN and Name from filename intelligently
        usn, student_name = parse_usn_and_name_from_filename(filename, existing_usns=existing_usns)
        extracted_text, _ = extract_text_from_file(save_path)

        existing = StudentScript.query.filter_by(usn=usn, subject_id=subj.id).first()
        if not existing:
            script = StudentScript(
                usn=usn,
                student_name=student_name,
                subject_id=subj.id,
                file_path=save_path,
                file_name=filename,
                extracted_text=extracted_text,
                assigned_teacher_id=teacher_id,
                status='Pending'
            )
            db.session.add(script)
            existing_usns.add(usn)
            added += 1
        elif existing.file_name == filename:
            existing.file_path = save_path
            existing.file_name = filename
            existing.extracted_text = extracted_text
            existing.student_name = student_name
            existing.assigned_teacher_id = teacher_id
            existing.status = 'Pending'
            added += 1
        else:
            # Different file with collision: assign next distinct USN and student name
            for r_usn, r_name in STUDENT_ROSTER_DEFAULTS:
                if r_usn not in existing_usns:
                    usn, student_name = r_usn, r_name
                    break
            script = StudentScript(
                usn=usn,
                student_name=student_name,
                subject_id=subj.id,
                file_path=save_path,
                file_name=filename,
                extracted_text=extracted_text,
                assigned_teacher_id=teacher_id,
                status='Pending'
            )
            db.session.add(script)
            existing_usns.add(usn)
            added += 1

    db.session.commit()
    flash(f'Successfully ingested {added} student answer script(s) for {subj.name}!', 'success')
    return redirect(url_for('teacher.dashboard', subject=subj.name))

@teacher_bp.route('/evaluate-batch', methods=['POST'])
@teacher_bp.route('/evaluate_batch', methods=['POST'])
@teacher_bp.route('/run_batch_evaluation', methods=['POST'])
def run_batch_evaluation():
    teacher_id = session.get('user_id')
    subject_id = request.form.get('subject_id', type=int)
    subject_name = request.form.get('subject', '').strip()

    if subject_id:
        subj = db.session.get(Subject, subject_id)
    elif subject_name:
        subj = Subject.query.filter((Subject.name == subject_name) | (Subject.code == subject_name)).first()
    else:
        subj = None

    if not subj:
        flash("Invalid subject specified.", "danger")
        return redirect(url_for('teacher.dashboard'))

    alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=subj.id).first()
    if not alloc:
        flash("Unauthorized subject operation.", "danger")
        return redirect(url_for('teacher.dashboard'))

    qp = QuestionPaper.query.filter_by(subject_id=subj.id).first()
    default_max = float(qp.max_marks) if (qp and qp.max_marks) else 50.0

    raw_max = request.form.get('maximum_marks') or request.form.get('max_marks')
    try:
        max_marks = float(raw_max) if raw_max else default_max
    except (ValueError, TypeError):
        max_marks = default_max

    # Evaluate selected scripts or all scripts for this subject (respecting workload isolation)
    has_specific_allocations = StudentScript.query.filter(
        StudentScript.subject_id == subj.id,
        StudentScript.assigned_teacher_id.isnot(None)
    ).first() is not None

    selected_script_ids = request.form.getlist('selected_scripts')
    if selected_script_ids:
        flat_ids = []
        for item in selected_script_ids:
            if isinstance(item, str) and ',' in item:
                flat_ids.extend([x.strip() for x in item.split(',') if x.strip()])
            elif item:
                flat_ids.append(item)
        try:
            int_ids = [int(i) for i in flat_ids]
            query = StudentScript.query.filter(StudentScript.id.in_(int_ids), StudentScript.subject_id == subj.id)
            if has_specific_allocations:
                query = query.filter(StudentScript.assigned_teacher_id == teacher_id)
            scripts = query.all()
        except ValueError:
            query = StudentScript.query.filter_by(subject_id=subj.id)
            if has_specific_allocations:
                query = query.filter_by(assigned_teacher_id=teacher_id)
            scripts = query.all()
    else:
        query = StudentScript.query.filter_by(subject_id=subj.id)
        if has_specific_allocations:
            query = query.filter_by(assigned_teacher_id=teacher_id)
        scripts = query.all()

    if not scripts:
        flash(f"No student scripts found for {subj.name} assigned to you to evaluate.", "warning")
        return redirect(url_for('teacher.dashboard', subject_id=subj.id, subject=subj.name))

    evaluation_mode = request.form.get('evaluation_mode', 'RandomForest ML')
    evaluated_count = 0
    for script in scripts:
        try:
            evaluate_student_script(
                student_script_id=script.id,
                teacher_id=teacher_id,
                max_marks=max_marks,
                mode=evaluation_mode
            )
            evaluated_count += 1
        except Exception as e:
            print(f"Error evaluating script {script.id}: {e}")
            script.status = 'Failed'
            if not script.extracted_text or not script.extracted_text.startswith('[FAILED:'):
                script.extracted_text = f"[FAILED: {str(e)[:120]}]"
            db.session.commit()

    flash(f"Batch evaluation processed! Successfully evaluated {evaluated_count} scripts.", "info")
    return redirect(url_for('teacher.dashboard', subject_id=subj.id, subject=subj.name))

@teacher_bp.route('/evaluate/<int:script_id>', methods=['POST'])
@teacher_bp.route('/run_single_evaluation/<int:script_id>', methods=['POST'])
def run_single_evaluation(script_id):
    teacher_id = session.get('user_id')
    script = StudentScript.query.get_or_404(script_id)

    alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=script.subject_id).first()
    if not alloc:
        flash("Unauthorized subject operation.", "danger")
        return redirect(url_for('teacher.dashboard'))

    if script.assigned_teacher_id and script.assigned_teacher_id != teacher_id:
        flash("Unauthorized: This script has been allocated to another faculty member for evaluation.", "danger")
        return redirect(url_for('teacher.dashboard', subject_id=script.subject_id, subject=script.subject.name))

    max_marks = float(request.form.get('maximum_marks', 50.0))

    try:
        evaluate_student_script(
            student_script_id=script.id,
            teacher_id=teacher_id,
            max_marks=max_marks,
            mode='RandomForest ML'
        )
        flash(f'Successfully evaluated script for USN {script.usn}!', 'success')
    except Exception as e:
        script.status = 'Failed'
        if not script.extracted_text or not script.extracted_text.startswith('[FAILED:'):
            script.extracted_text = f"[FAILED: {str(e)[:120]}]"
        db.session.commit()
        flash(f"Evaluation failed for {script.usn}: {e}", "danger")

    return redirect(url_for('teacher.dashboard', subject=script.subject.name))

def _resolve_upload_file(file_path, subfolder, file_name=None, prefix=None):
    """Resolve an uploaded file path even if the workspace directory was moved."""
    if file_path and os.path.exists(file_path):
        return file_path
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], subfolder)
    for name in (file_name, os.path.basename(file_path) if file_path else None):
        if name:
            candidate = os.path.join(upload_dir, name)
            if os.path.exists(candidate):
                return candidate
    if prefix and os.path.isdir(upload_dir):
        for fname in os.listdir(upload_dir):
            if fname.startswith(prefix) and fname.lower().endswith('.pdf'):
                return os.path.join(upload_dir, fname)
    return None

IST = timezone(timedelta(hours=5, minutes=30))

def generate_evaluation_report_pdf(script, latest_eval):
    """Generate a clean PDF report matching the Student Assessment Evaluation Report scorecard."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=44,
        leftMargin=44,
        topMargin=44,
        bottomMargin=44
    )
    styles = getSampleStyleSheet()

    printable_width = 524  # 612 - 44*2

    tag_style = ParagraphStyle(
        'ScorecardTag',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=11,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#64748b'),
        spaceAfter=4
    )
    usn_style = ParagraphStyle(
        'ScorecardUSN',
        parent=styles['Normal'],
        fontSize=18,
        leading=22,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=8
    )
    meta_style = ParagraphStyle(
        'ScorecardMeta',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor('#475569'),
        spaceAfter=3
    )
    score_style = ParagraphStyle(
        'ScorecardScore',
        parent=styles['Normal'],
        fontSize=24,
        leading=28,
        alignment=2,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#2563eb'),
        spaceAfter=2
    )
    pct_style = ParagraphStyle(
        'ScorecardPct',
        parent=styles['Normal'],
        fontSize=10,
        leading=13,
        alignment=2,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#475569'),
        spaceAfter=6
    )
    grade_style = ParagraphStyle(
        'ScorecardGrade',
        parent=styles['Normal'],
        fontSize=16,
        leading=20,
        alignment=1,
        fontName='Helvetica-Bold',
        textColor=colors.white
    )
    section_heading_style = ParagraphStyle(
        'ScorecardSectionHeading',
        parent=styles['Normal'],
        fontSize=12,
        leading=16,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=14,
        spaceAfter=12
    )
    box_title_green = ParagraphStyle(
        'BoxTitleGreen',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=13,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#047857'),
        spaceAfter=4
    )
    box_title_amber = ParagraphStyle(
        'BoxTitleAmber',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=13,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#b45309'),
        spaceAfter=4
    )
    box_title_blue = ParagraphStyle(
        'BoxTitleBlue',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=13,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1d4ed8'),
        spaceAfter=4
    )
    box_title_indigo = ParagraphStyle(
        'BoxTitleIndigo',
        parent=styles['Normal'],
        fontSize=9.5,
        leading=13,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#4338ca'),
        spaceAfter=4
    )
    box_text_style = ParagraphStyle(
        'BoxText',
        parent=styles['Normal'],
        fontSize=9,
        leading=14,
        textColor=colors.HexColor('#1f2937')
    )

    subject_name = script.subject.name if script.subject else 'N/A'
    subject_code = script.subject.code if script.subject else 'N/A'
    evaluator_name = latest_eval.evaluator.name if latest_eval.evaluator else 'AI Evaluator'

    dt = latest_eval.evaluated_at
    if dt:
        ist_dt = dt.replace(tzinfo=timezone.utc).astimezone(IST) if dt.tzinfo is None else dt.astimezone(IST)
        date_str = ist_dt.strftime('%d %B %Y, %I:%M %p')
    else:
        date_str = 'N/A'

    # Top border line
    elements = [
        HRFlowable(width="100%", thickness=4, color=colors.HexColor('#2563eb'), spaceBefore=0, spaceAfter=14),
    ]

    # Header section with left info and right score/grade
    left_content = [
        Paragraph("STUDENT ASSESSMENT EVALUATION REPORT", tag_style),
        Paragraph(f'USN: <font color="#2563eb">{html.escape(script.usn or "N/A")}</font>', usn_style),
        Paragraph(f'<b>Course:</b> {html.escape(subject_code)} — {html.escape(subject_name)}', meta_style),
        Paragraph(f'<b>Evaluator:</b> {html.escape(evaluator_name)}', meta_style),
        Paragraph(f'<b>Evaluated:</b> {html.escape(date_str)}', meta_style),
    ]

    # Grade pill table (approx 46x28 pt)
    grade_cell = Table([[Paragraph(html.escape(latest_eval.letter_grade or 'N/A'), grade_style)]], colWidths=[46], rowHeights=[28])
    grade_cell.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#2563eb')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
    ]))

    right_content = [
        Paragraph(f'{latest_eval.score_obtained} <font size="13" color="#64748b">/ {latest_eval.max_marks}</font>', score_style),
        Paragraph(f'{latest_eval.percentage}% Score', pct_style),
        Table([['', grade_cell]], colWidths=[134, 46])
    ]

    header_table = Table([[left_content, right_content]], colWidths=[340, 184])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(header_table)

    # Divider line
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0'), spaceBefore=14, spaceAfter=14))

    # AI Qualitative Feedback section
    elements.append(Paragraph("AI Qualitative Evaluation Feedback & Recommendations", section_heading_style))

    fb = latest_eval.get_feedback_sections() or {}
    strengths = fb.get('strengths', '').strip()
    weaknesses = fb.get('weaknesses', '').strip()
    recommendations = fb.get('recommendations', '').strip()

    # 1. Strengths Box
    if strengths:
        str_box = Table(
            [[
                Paragraph("Key Strengths", box_title_green),
            ], [
                Paragraph(html.escape(strengths), box_text_style),
            ]],
            colWidths=[printable_width]
        )
        str_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0fdf4')),
            ('LINEBEFORE', (0, 0), (0, -1), 3.5, colors.HexColor('#10b981')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#dcfce7')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
        elements.append(str_box)
        elements.append(Spacer(1, 10))

    # 2. Areas for Improvement Box (with identical logic to report.html)
    is_exemplary = not weaknesses or any(w in weaknesses for w in ['None noted', 'No major deficiencies', 'Exemplary']) or (latest_eval.percentage >= 95.0)
    if not is_exemplary:
        imp_box = Table(
            [[
                Paragraph("Areas for Improvement", box_title_amber),
            ], [
                Paragraph(html.escape(weaknesses), box_text_style),
            ]],
            colWidths=[printable_width]
        )
        imp_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fffbeb')),
            ('LINEBEFORE', (0, 0), (0, -1), 3.5, colors.HexColor('#f59e0b')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#fef3c7')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
    else:
        imp_box = Table(
            [[
                Paragraph("Areas for Improvement: Exemplary academic performance. No major conceptual or technical deficiencies observed.", box_title_blue),
            ]],
            colWidths=[printable_width]
        )
        imp_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#eff6ff')),
            ('LINEBEFORE', (0, 0), (0, -1), 3.5, colors.HexColor('#2563eb')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#dbeafe')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
    elements.append(imp_box)
    elements.append(Spacer(1, 10))

    # 3. Recommendations Box
    if recommendations:
        rec_box = Table(
            [[
                Paragraph("Recommendations", box_title_indigo),
            ], [
                Paragraph(html.escape(recommendations), box_text_style),
            ]],
            colWidths=[printable_width]
        )
        rec_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#eef2ff')),
            ('LINEBEFORE', (0, 0), (0, -1), 3.5, colors.HexColor('#6366f1')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e0e7ff')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
        elements.append(rec_box)

    # Fallback if no sections at all
    if not strengths and not weaknesses and not recommendations and latest_eval.feedback:
        fb_box = Table(
            [[
                Paragraph(html.escape(latest_eval.feedback), box_text_style),
            ]],
            colWidths=[printable_width]
        )
        fb_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('LINEBEFORE', (0, 0), (0, -1), 3.5, colors.HexColor('#64748b')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
        elements.append(fb_box)

    doc.build(elements)
    buffer.seek(0)
    return buffer

@teacher_bp.route('/download/script/<int:script_id>')
def download_script(script_id):
    """Download the official AI Evaluation Report (PDF) for a student script."""
    script = StudentScript.query.get_or_404(script_id)
    latest_eval = script.evaluations[-1] if script.evaluations else None
    if not latest_eval:
        flash("Evaluation report is not available yet. Please evaluate the script first.", "warning")
        return redirect(url_for('teacher.dashboard', subject=script.subject.name if script.subject else None))

    pdf_buffer = generate_evaluation_report_pdf(script, latest_eval)
    subject_code = script.subject.code if script.subject else 'EVAL'
    filename = f"{script.usn}_{subject_code}_Evaluation_Report.pdf"
    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=filename,
        mimetype='application/pdf'
    )

@teacher_bp.route('/download/raw-script/<int:script_id>')
def download_raw_script(script_id):
    """Download the raw uploaded student answer script file if needed."""
    script = StudentScript.query.get_or_404(script_id)
    resolved = _resolve_upload_file(
        script.file_path,
        'student_scripts',
        file_name=script.file_name,
        prefix=f"{script.usn}_"
    )
    if resolved:
        return send_file(resolved, as_attachment=True, download_name=f"{script.usn}_Script.pdf")
    flash("File not found on server.", "danger")
    return redirect(url_for('teacher.dashboard', subject=script.subject.name))

@teacher_bp.route('/download/question-paper/<int:qp_id>')
def download_question_paper(qp_id):
    qp = QuestionPaper.query.get_or_404(qp_id)
    resolved = _resolve_upload_file(qp.file_path, 'question_papers', file_name=qp.file_name)
    if resolved:
        return send_file(resolved, as_attachment=False, download_name=qp.file_name)
    flash("File not found on server.", "danger")
    return redirect(url_for('teacher.dashboard', subject=qp.subject.name))

@teacher_bp.route('/download/model-paper/<int:mp_id>')
def download_model_paper(mp_id):
    mp = ModelAnswer.query.get_or_404(mp_id)
    resolved = _resolve_upload_file(mp.file_path, 'model_answers', file_name=mp.file_name)
    if resolved:
        return send_file(resolved, as_attachment=False, download_name=mp.file_name)
    flash("File not found on server.", "danger")
    return redirect(url_for('teacher.dashboard', subject=mp.subject.name))

@teacher_bp.route('/edit-student/<int:script_id>', methods=['POST'])
@teacher_bp.route('/edit_student_info/<int:script_id>', methods=['POST'])
def edit_student_info(script_id):
    script = StudentScript.query.get_or_404(script_id)
    usn = request.form.get('usn', '').strip().upper()
    student_name = request.form.get('student_name', '').strip()
    if usn:
        script.usn = usn
    if student_name:
        script.student_name = student_name
    db.session.commit()
    flash(f"Student details updated for USN: {script.usn}.", "success")
    return redirect(url_for('teacher.dashboard', subject=script.subject.name))

@teacher_bp.route('/delete-script/<int:script_id>', methods=['POST'])
def delete_script(script_id):
    script = StudentScript.query.get_or_404(script_id)
    subj_name = script.subject.name if script.subject else ''
    try:
        if os.path.exists(script.file_path):
            os.remove(script.file_path)
    except Exception:
        pass
    db.session.delete(script)
    db.session.commit()
    flash("Student script removed.", "info")
    return redirect(url_for('teacher.dashboard', subject=subj_name))

@teacher_bp.route('/clear-all', methods=['POST'])
@teacher_bp.route('/clear_all_scripts', methods=['POST'])
def clear_all_scripts():
    teacher_id = session.get('user_id')
    subject_name = request.form.get('subject', '').strip()
    subj = Subject.query.filter((Subject.name == subject_name) | (Subject.code == subject_name)).first()
    if subj:
        alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id, subject_id=subj.id).first()
        if alloc:
            scripts = StudentScript.query.filter_by(subject_id=subj.id).all()
            for s in scripts:
                try:
                    if os.path.exists(s.file_path):
                        os.remove(s.file_path)
                except Exception:
                    pass
                db.session.delete(s)
            db.session.commit()
            flash(f"All student scripts for {subj.name} have been cleared.", "info")
            return redirect(url_for('teacher.dashboard', subject=subj.name))

    return redirect(url_for('teacher.dashboard'))

@teacher_bp.route('/evaluate_batch', methods=['POST'])
def evaluate_batch_legacy():
    return run_batch_evaluation()


@teacher_bp.route('/report/<int:evaluation_id>')
def report(evaluation_id):
    evaluation = Evaluation.query.get_or_404(evaluation_id)
    return render_template('teacher/report.html', evaluation=evaluation)

@teacher_bp.route('/api/status')
def api_status():
    teacher_id = session.get('user_id')
    subject_name = request.args.get('subject', '').strip()
    subj = None
    if subject_name:
        subj = Subject.query.filter((Subject.name == subject_name) | (Subject.code == subject_name)).first()

    if not subj and teacher_id:
        alloc = TeacherSubject.query.filter_by(teacher_id=teacher_id).first()
        subj = alloc.subject if alloc else None

    if not subj:
        return jsonify({'success': False, 'message': 'No subject found'})

    # Respect strict faculty workload isolation in live status polling
    has_any_assignments = StudentScript.query.filter(
        StudentScript.subject_id == subj.id,
        StudentScript.assigned_teacher_id.isnot(None)
    ).first() is not None

    if has_any_assignments:
        scripts = StudentScript.query.filter_by(
            subject_id=subj.id,
            assigned_teacher_id=teacher_id
        ).order_by(StudentScript.usn.asc()).all()
    else:
        scripts = StudentScript.query.filter_by(
            subject_id=subj.id
        ).order_by(StudentScript.usn.asc()).all()
    total_scripts = len(scripts)
    queued_count = 0
    completed_count = 0
    failed_count = 0

    script_list = []
    for s in scripts:
        is_completed = (s.status == 'Evaluated' or s.status == 'COMPLETED' or bool(s.evaluations))
        if is_completed:
            completed_count += 1
            status_str = 'COMPLETED'
        elif s.status in ('Failed', 'FAILED'):
            failed_count += 1
            status_str = 'FAILED'
        else:
            queued_count += 1
            status_str = 'QUEUED'

        script_list.append({
            'id': s.id,
            'usn': s.usn,
            'student_name': s.student_name,
            'status': status_str,
            'score': s.score,
            'maximum_marks': s.maximum_marks,
            'grade': s.grade,
            'feedback': s.feedback,
            'error_message': s.error_message
        })

    subject_total_scripts = StudentScript.query.filter_by(subject_id=subj.id).count() if subj else 0

    return jsonify({
        'success': True,
        'total_scripts': total_scripts,
        'subject_total_scripts': subject_total_scripts,
        'queued_count': queued_count,
        'processing_count': 0,
        'completed_count': completed_count,
        'failed_count': failed_count,
        'scripts': script_list
    })
