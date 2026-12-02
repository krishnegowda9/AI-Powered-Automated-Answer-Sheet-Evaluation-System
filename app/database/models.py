import json
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app.database import db

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='teacher') # 'admin', 'teacher', 'student'
    department = db.Column(db.String(120), default='Computer Science & Engineering')
    is_active = db.Column(db.Boolean, default=True)
    password_set_by_admin = db.Column(db.Boolean, default=False)
    assigned_password = db.Column(db.String(128), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    allocations = db.relationship('TeacherSubject', backref='teacher', cascade='all, delete-orphan', lazy=True)
    evaluations = db.relationship('Evaluation', backref='evaluator', lazy=True)

    def set_password(self, password: str, by_admin: bool = False):
        self.password_hash = generate_password_hash(password)
        if by_admin:
            self.password_set_by_admin = True
            self.assigned_password = password

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'department': self.department,
            'is_active': self.is_active,
            'password_set_by_admin': bool(self.password_set_by_admin),
            'assigned_password': self.assigned_password if self.password_set_by_admin else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Subject(db.Model):
    __tablename__ = 'subjects'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    allocations = db.relationship('TeacherSubject', backref='subject', cascade='all, delete-orphan', lazy=True)
    student_scripts = db.relationship('StudentScript', backref='subject', cascade='all, delete-orphan', lazy=True)
    question_papers = db.relationship('QuestionPaper', backref='subject', cascade='all, delete-orphan', lazy=True)
    model_answers = db.relationship('ModelAnswer', backref='subject', cascade='all, delete-orphan', lazy=True)
    evaluations = db.relationship('Evaluation', backref='subject', cascade='all, delete-orphan', lazy=True)

    @property
    def scripts(self):
        return self.student_scripts

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'description': self.description or '',
            'script_count': len(self.student_scripts) if self.student_scripts else 0
        }


class TeacherSubject(db.Model):
    __tablename__ = 'teacher_subjects'

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    academic_year = db.Column(db.String(20), default='2026-2027')
    semester = db.Column(db.String(20), default='Sem 6')
    allocated_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('teacher_id', 'subject_id', name='unique_teacher_subject'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'teacher_id': self.teacher_id,
            'teacher_name': self.teacher.name if self.teacher else '',
            'subject_id': self.subject_id,
            'subject_name': self.subject.name if self.subject else '',
            'subject_code': self.subject.code if self.subject else '',
            'academic_year': self.academic_year,
            'semester': self.semester
        }


class StudentScript(db.Model):
    __tablename__ = 'student_scripts'

    id = db.Column(db.Integer, primary_key=True)
    usn = db.Column(db.String(30), nullable=False, index=True)
    student_name = db.Column(db.String(120), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    file_path = db.Column(db.String(256), nullable=False)
    file_name = db.Column(db.String(120), nullable=False)
    extracted_text = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending') # 'Pending', 'Evaluated'
    assigned_teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    assigned_teacher = db.relationship('User', foreign_keys=[assigned_teacher_id], lazy=True)
    evaluations = db.relationship('Evaluation', backref='student_script', cascade='all, delete-orphan', lazy=True)

    @property
    def filename(self):
        return self.file_name

    @property
    def score(self):
        return self.evaluations[-1].score_obtained if self.evaluations else None

    @property
    def maximum_marks(self):
        return self.evaluations[-1].max_marks if self.evaluations else 50.0

    @property
    def percentage(self):
        return self.evaluations[-1].percentage if self.evaluations else None

    @property
    def grade(self):
        return self.evaluations[-1].letter_grade if self.evaluations else None

    @property
    def feedback(self):
        return self.evaluations[-1].feedback if self.evaluations else None

    @property
    def assigned_faculty_name(self):
        if self.assigned_teacher:
            return self.assigned_teacher.name
        return "Unassigned"

    @property
    def evaluation_mode(self):
        return self.evaluations[-1].evaluation_mode if self.evaluations else None

    @property
    def error_message(self):
        if (self.status == 'Failed' or self.status == 'FAILED') and self.extracted_text and self.extracted_text.startswith('[FAILED: '):
            return self.extracted_text[9:].rstrip(']')
        if self.status == 'Failed' or self.status == 'FAILED':
            return 'Script unreadable or corrupted'
        return None

    @property
    def display_status(self):
        return 'COMPLETED' if (self.status == 'Evaluated' or self.evaluations) else 'QUEUED'

    def to_dict(self):
        latest_eval = self.evaluations[-1] if self.evaluations else None
        return {
            'id': self.id,
            'usn': self.usn,
            'student_name': self.student_name,
            'subject_id': self.subject_id,
            'subject_name': self.subject.name if self.subject else '',
            'file_name': self.file_name,
            'filename': self.file_name,
            'status': self.display_status,
            'score': latest_eval.score_obtained if latest_eval else None,
            'maximum_marks': latest_eval.max_marks if latest_eval else 50.0,
            'max_marks': latest_eval.max_marks if latest_eval else 50.0,
            'percentage': latest_eval.percentage if latest_eval else None,
            'grade': latest_eval.letter_grade if latest_eval else None,
            'feedback': latest_eval.feedback if latest_eval else None,
            'assigned_teacher_id': self.assigned_teacher_id,
            'assigned_teacher_name': self.assigned_teacher.name if self.assigned_teacher else 'Unassigned',
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M') if self.uploaded_at else ''
        }


class QuestionPaper(db.Model):
    __tablename__ = 'question_papers'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    file_path = db.Column(db.String(256), nullable=False)
    file_name = db.Column(db.String(120), nullable=False)
    extracted_text = db.Column(db.Text, nullable=True)
    max_marks = db.Column(db.Float, default=50.0)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def filename(self):
        return self.file_name

    @property
    def question_breakdown(self):
        if not self.extracted_text:
            return []
        import re
        matches = re.findall(r'(?:Question|Q\.?|###\s*Question)\s*(\d+)[\s:]*\(?(\d+)\s*Marks?\)?', self.extracted_text, re.I)
        return [{'q_num': m[0], 'marks': int(m[1])} for m in matches]

    def get_parsed_questions(self):
        """Parse extracted_text into structured list of individual questions with question numbers, marks, and text."""
        if not self.extracted_text:
            return []
        import re
        text = self.extracted_text.strip()
        
        # Clean out common document title prefixes if mixed in
        if "Department" in text and "Course:" in text:
            # find first occurrence of Question
            m_start = re.search(r'(?:###\s*)?(?:Question|Q\.?)\s*\d+', text, re.I)
            if m_start:
                text = text[m_start.start():].strip()

        pattern = r'(?:###\s*)?(?:Question|Q\.?)\s*(\d+)[\s:]*(?:\(?(\d+)\s*Marks?\)?[:\s-]*)?(.*?)(?=(?:###\s*)?(?:Question|Q\.?)\s*\d+|$)'
        matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
        questions = []
        for m in matches:
            q_num = m[0].strip()
            marks = m[1].strip() if m[1] else ""
            q_body = m[2].strip()
            # Clean up trailing marks if captured in body
            if not marks:
                marks_m = re.match(r'^\(?(\d+)\s*Marks?\)?[:\s-]*(.*)', q_body, re.I | re.DOTALL)
                if marks_m:
                    marks = marks_m.group(1)
                    q_body = marks_m.group(2).strip()
            if q_body:
                questions.append({
                    'number': q_num,
                    'marks': marks or "15",
                    'text': q_body
                })
        if not questions and text:
            numbered = re.findall(r'(?:^|\n)(\d+)\.\s+(.*?)(?=(?:\n\d+\.)|$)', text, re.DOTALL)
            if numbered:
                for num, q_body in numbered:
                    questions.append({
                        'number': num.strip(),
                        'marks': '15',
                        'text': q_body.strip()
                    })
            else:
                questions.append({'number': '1', 'marks': str(int(self.max_marks or 50)), 'text': text})
        return questions

    def to_dict(self):
        return {
            'id': self.id,
            'subject_id': self.subject_id,
            'subject_name': self.subject.name if self.subject else '',
            'title': self.title,
            'file_name': self.file_name,
            'filename': self.file_name,
            'max_marks': self.max_marks or 50.0,
            'question_breakdown': self.question_breakdown,
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M') if self.uploaded_at else ''
        }


class ModelAnswer(db.Model):
    __tablename__ = 'model_answers'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    question_paper_id = db.Column(db.Integer, db.ForeignKey('question_papers.id'), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    file_path = db.Column(db.String(256), nullable=False)
    file_name = db.Column(db.String(120), nullable=False)
    extracted_text = db.Column(db.Text, nullable=True)
    key_concepts = db.Column(db.Text, nullable=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def filename(self):
        return self.file_name

    def get_question_answers(self):
        """Parse model answer into question-wise entries (Question 1, Question 2, Question 3, etc.)."""
        if not self.extracted_text:
            return []
        import re
        text = self.extracted_text.strip()

        # Remove header like 'Canonical Model Answer' if present
        text = re.sub(r'(?:###\s*)?Canonical\s*Model\s*Answer[:\s]*', '', text, flags=re.I).strip()
        # Remove Core Evaluation Keywords block if present
        keywords_idx = re.search(r'(?:###\s*)?Core\s*Evaluation\s*Keywords[:\s]*', text, re.I)
        if keywords_idx:
            text = text[:keywords_idx.start()].strip()

        # Match Question N Model Answer or N. format
        pattern = r'(?:###\s*)?(?:Question\s*(\d+)(?:\s*Model\s*Answer)?|(\d+)\.)[\s:]*(?:\(?(\d+)\s*Marks?\)?[:\s-]*)?(.*?)(?=(?:###\s*)?(?:Question\s*\d+|(?:\n|^)\d+\.)|$)'
        matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
        answers = []
        for m in matches:
            q_num = (m[0] or m[1]).strip()
            marks = m[2].strip() if m[2] else ""
            ans_body = m[3].strip()
            # If marks was captured inside the body
            if not marks:
                m_marks = re.match(r'^\(?(\d+)\s*Marks?\)?[:\s-]*(.*)', ans_body, re.I | re.DOTALL)
                if m_marks:
                    marks = m_marks.group(1)
                    ans_body = m_marks.group(2).strip()
            if ans_body:
                answers.append({
                    'number': q_num,
                    'marks': marks,
                    'answer': ans_body
                })
        if not answers and text:
            paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
            for idx, p in enumerate(paragraphs, 1):
                answers.append({
                    'number': str(idx),
                    'marks': '',
                    'answer': p
                })
        return answers

    def to_dict(self):
        return {
            'id': self.id,
            'subject_id': self.subject_id,
            'subject_name': self.subject.name if self.subject else '',
            'title': self.title,
            'file_name': self.file_name,
            'filename': self.file_name,
            'key_concepts': self.key_concepts,
            'uploaded_at': self.uploaded_at.strftime('%Y-%m-%d %H:%M') if self.uploaded_at else ''
        }


class Evaluation(db.Model):
    __tablename__ = 'evaluations'

    id = db.Column(db.Integer, primary_key=True)
    student_script_id = db.Column(db.Integer, db.ForeignKey('student_scripts.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    max_marks = db.Column(db.Float, default=100.0)
    score_obtained = db.Column(db.Float, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    letter_grade = db.Column(db.String(5), nullable=False) # A+, A, B+, B, C, P, F
    evaluation_mode = db.Column(db.String(40), default='RandomForest ML')
    features_json = db.Column(db.Text, nullable=True)
    rubric_breakdown_json = db.Column(db.Text, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    evaluated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_features(self):
        if not self.features_json:
            return {}
        try:
            return json.loads(self.features_json)
        except Exception:
            return {}

    def get_rubric_breakdown(self):
        if not self.rubric_breakdown_json:
            return {}
        try:
            return json.loads(self.rubric_breakdown_json)
        except Exception:
            return {}

    def get_feedback_sections(self):
        """Parse structured feedback into {strengths, weaknesses, recommendations}."""
        if not self.feedback:
            return {'strengths': '', 'weaknesses': '', 'recommendations': ''}
        text = self.feedback.replace('**', '').strip()
        
        strengths, weaknesses, recommendations = "", "", ""
        if "Strengths:" in text:
            p1 = text.split("Strengths:", 1)[1]
            if "Areas for Improvement:" in p1:
                strengths, rem = p1.split("Areas for Improvement:", 1)
                if "Recommendations:" in rem:
                    weaknesses, recommendations = rem.split("Recommendations:", 1)
                else:
                    weaknesses = rem
            elif "Recommendations:" in p1:
                strengths, recommendations = p1.split("Recommendations:", 1)
            else:
                strengths = p1
        elif "Recommendations:" in text:
            strengths, recommendations = text.split("Recommendations:", 1)
        else:
            strengths = text
            
        return {
            'strengths': strengths.strip(),
            'weaknesses': weaknesses.strip(),
            'recommendations': recommendations.strip()
        }

    def to_dict(self):
        return {
            'id': self.id,
            'student_script_id': self.student_script_id,
            'usn': self.student_script.usn if self.student_script else '',
            'student_name': self.student_script.student_name if self.student_script else '',
            'teacher_name': self.evaluator.name if self.evaluator else '',
            'subject_name': self.subject.name if self.subject else '',
            'max_marks': self.max_marks,
            'score_obtained': self.score_obtained,
            'percentage': self.percentage,
            'letter_grade': self.letter_grade,
            'evaluation_mode': self.evaluation_mode,
            'features': self.get_features(),
            'rubric_breakdown': self.get_rubric_breakdown(),
            'feedback': self.feedback or '',
            'evaluated_at': self.evaluated_at.strftime('%Y-%m-%d %H:%M:%S') if self.evaluated_at else ''
        }
