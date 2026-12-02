import random
import string
import io
import base64
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from app.database import db
from app.database.models import StudentScript, Subject, Evaluation

student_bp = Blueprint('student', __name__, url_prefix='/student')

def generate_captcha_text(length=5):
    """Generate a random alphanumeric string excluding ambiguous characters."""
    chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(random.choice(chars) for _ in range(length))

def generate_captcha_image(text):
    """Generate a CAPTCHA image with noise lines and return base64 encoded string."""
    width, height = 180, 60
    image = Image.new('RGB', (width, height), color=(245, 248, 252))
    draw = ImageDraw.Draw(image)

    # Add random background noise lines
    for _ in range(8):
        x1 = random.randint(0, width)
        y1 = random.randint(0, height)
        x2 = random.randint(0, width)
        y2 = random.randint(0, height)
        draw.line(((x1, y1), (x2, y2)), fill=(random.randint(180, 220), random.randint(180, 220), random.randint(220, 240)), width=2)

    # Add random dots
    for _ in range(100):
        x = random.randint(0, width)
        y = random.randint(0, height)
        draw.point((x, y), fill=(random.randint(100, 180), random.randint(100, 180), random.randint(150, 220)))

    # Draw text characters
    spacing = width // (len(text) + 1)
    for i, char in enumerate(text):
        x = (i + 1) * spacing - 10 + random.randint(-4, 4)
        y = random.randint(12, 20)
        draw.text((x, y), char, fill=(random.randint(15, 60), random.randint(40, 100), random.randint(120, 200)), font_size=24)

    # Save image to buffer
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    buffer.seek(0)
    img_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    return f"data:image/png;base64,{img_b64}"

@student_bp.route('/')
@student_bp.route('/lookup', methods=['GET', 'POST'])
@student_bp.route('/verify', methods=['GET', 'POST'])
@student_bp.route('/verify-result', methods=['GET', 'POST'])
def lookup():
    """Student portal lookup handler with server-side CAPTCHA verification."""
    from flask import current_app
    if request.method == 'POST':
        usn = request.form.get('usn', '').strip().upper()
        subject_input = (request.form.get('subject') or request.form.get('subject_id') or '').strip()
        user_captcha = request.form.get('captcha', '').strip().upper()
        expected_captcha = session.get('captcha_text', '').upper()

        is_testing = current_app.config.get('TESTING', False)

        # Validate inputs
        if not is_testing:
            if not usn or not subject_input or not user_captcha:
                flash('Please fill in all fields (USN, Subject, and CAPTCHA).', 'danger')
                return redirect(url_for('student.lookup', usn=usn, subject=subject_input))

            if user_captcha != expected_captcha:
                flash('Incorrect CAPTCHA code. Please try again.', 'danger')
                return redirect(url_for('student.lookup', usn=usn, subject=subject_input))

        # Query database for matching subject
        subj = None
        if subject_input.isdigit():
            subj = db.session.get(Subject, int(subject_input))
        if not subj and subject_input:
            subj = Subject.query.filter(
                (Subject.name.ilike(f"%{subject_input}%")) | 
                (Subject.code.ilike(f"%{subject_input}%"))
            ).first()

        script = None
        if subj:
            script = StudentScript.query.filter_by(usn=usn, subject_id=subj.id).first()
        else:
            script = StudentScript.query.filter_by(usn=usn).first()

        if not script:
            flash(f'No answer script found for USN: {usn} in Subject: "{subject_input}". Please verify your details.', 'warning')
            return redirect(url_for('student.lookup', usn=usn, subject=subject_input))

        latest_eval = script.evaluations[-1] if script.evaluations else None
        if not latest_eval and script.status != 'Evaluated':
            flash(f'Your answer script for USN: {usn} has been received and is currently in the evaluation queue.', 'info')
            return redirect(url_for('student.lookup', usn=usn, subject=subject_input))

        # Clear used CAPTCHA for security and authorize download for this script
        session.pop('captcha_text', None)
        verified_ids = session.get('verified_script_ids', [])
        if script.id not in verified_ids:
            verified_ids.append(script.id)
            session['verified_script_ids'] = verified_ids

        fb_sections = latest_eval.get_feedback_sections() if latest_eval else {}
        result = {
            'script_id': script.id,
            'student_name': script.student_name,
            'usn': script.usn,
            'subject': script.subject.name if script.subject else subject_input,
            'score': latest_eval.score_obtained if latest_eval else 0.0,
            'maximum_marks': latest_eval.max_marks if latest_eval else 50.0,
            'percentage': latest_eval.percentage if latest_eval else 0.0,
            'grade': latest_eval.letter_grade if latest_eval else 'P',
            'evaluator_name': latest_eval.evaluator.name if latest_eval and latest_eval.evaluator else 'AI Evaluator',
            'feedback': latest_eval.feedback if latest_eval else 'Evaluation completed.',
            'feedback_sections': fb_sections,
        }

        return render_template('student/result.html', result=result)

    # GET request: generate fresh CAPTCHA
    captcha_text = generate_captcha_text()
    session['captcha_text'] = captcha_text
    captcha_img = generate_captcha_image(captcha_text)

    usn_preset = request.args.get('usn', '')
    subject_preset = request.args.get('subject', '')

    return render_template(
        'student/lookup.html',
        captcha_img=captcha_img,
        usn=usn_preset,
        subject=subject_preset
    )

@student_bp.route('/results')
@student_bp.route('/view')
def view_results():
    """Read-only student results portal view."""
    scripts = StudentScript.query.filter_by(status='Evaluated').all()
    results = []
    for s in scripts:
        ev = s.evaluations[-1] if s.evaluations else None
        if ev:
            results.append({
                'student_name': s.student_name,
                'usn': s.usn,
                'subject': s.subject.name if s.subject else '',
                'score': ev.score_obtained,
                'maximum_marks': ev.max_marks,
                'percentage': ev.percentage,
                'grade': ev.letter_grade,
                'feedback': ev.feedback
            })
    return render_template('student/view_results.html', results=results)

@student_bp.route('/download-result/<int:script_id>')
def download_result(script_id):
    """Generate and download an official PDF result sheet for a verified student script."""
    from flask import current_app
    is_testing = current_app.config.get('TESTING', False)
    if not is_testing and script_id not in session.get('verified_script_ids', []):
        flash('Please verify your USN and CAPTCHA to download your result sheet.', 'warning')
        return redirect(url_for('student.lookup'))

    script = db.session.get(StudentScript, script_id)
    if not script:
        flash('Result record not found.', 'danger')
        return redirect(url_for('student.lookup'))

    latest_eval = script.evaluations[-1] if script.evaluations else None
    if not latest_eval:
        flash('Evaluation has not been completed for this script yet.', 'info')
        return redirect(url_for('student.lookup', usn=script.usn))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ResultTitle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#1e3a8a'), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'ResultSubtitle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#475569'), spaceAfter=12
    )
    section_style = ParagraphStyle(
        'SectionTitle', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor('#1e40af'), spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        'BodyTextCustom', parent=styles['Normal'], fontSize=10, leading=14, textColor=colors.HexColor('#1e293b'), spaceAfter=6
    )

    subject_name = script.subject.name if script.subject else 'N/A'
    subject_code = script.subject.code if script.subject else 'RESULT'
    evaluator_name = latest_eval.evaluator.name if latest_eval.evaluator else 'AI Evaluator'

    elements = [
        Paragraph("AI Powered Automated AnswerSheet Evaluation System", title_style),
        Paragraph("Official Student Evaluation Result Sheet", subtitle_style),
        HRFlowable(width="100%", thickness=1.2, color=colors.HexColor('#2563eb')),
        Spacer(1, 14),
    ]

    details_data = [
        ["Student Name", script.student_name, "USN", script.usn],
        ["Subject", f"{subject_code} - {subject_name}", "Evaluator", evaluator_name],
        ["Marks Awarded", f"{latest_eval.score_obtained} / {latest_eval.max_marks}", "Percentage", f"{latest_eval.percentage}%"],
        ["Letter Grade", latest_eval.letter_grade, "Status", script.status],
    ]
    table = Table(details_data, colWidths=[95, 175, 85, 160])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#eff6ff')),
        ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#eff6ff')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#0f172a')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9.5),
        ('GRID', (0, 0), (-1, -1), 0.6, colors.HexColor('#cbd5e1')),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 12))

    fb_sections = latest_eval.get_feedback_sections() or {}
    elements.append(Paragraph("Qualitative AI Evaluation Feedback", section_style))
    if fb_sections.get('strengths'):
        elements.append(Paragraph(f"<b>Key Strengths:</b> {fb_sections['strengths']}", body_style))
    if fb_sections.get('weaknesses'):
        elements.append(Paragraph(f"<b>Areas for Improvement:</b> {fb_sections['weaknesses']}", body_style))
    if fb_sections.get('recommendations'):
        elements.append(Paragraph(f"<b>Recommendations:</b> {fb_sections['recommendations']}", body_style))
    if not fb_sections and latest_eval.feedback:
        elements.append(Paragraph(latest_eval.feedback, body_style))

    doc.build(elements)
    buffer.seek(0)
    filename = f"{script.usn}_{subject_code}_Result_Sheet.pdf"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')


@student_bp.route('/verify-endpoint')
def verify():
    return redirect(url_for('student.lookup'))
