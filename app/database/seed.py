import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from app.database import db
from app.database.models import User, Subject, TeacherSubject, StudentScript, QuestionPaper, ModelAnswer

def create_pdf(filepath: str, title: str, subtitle: str, content_paragraphs: list):
    """Generate a clean, structured academic PDF using reportlab."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    styles = getSampleStyleSheet()

    header_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=4
    )

    sub_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=12
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor('#334155'),
        spaceAfter=10
    )

    heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#2563EB'),
        spaceBefore=10,
        spaceAfter=6
    )

    story = [
        Paragraph(title, header_style),
        Paragraph(subtitle, sub_style),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor('#CBD5E1'), spaceBefore=4, spaceAfter=14)
    ]

    for p in content_paragraphs:
        if p.startswith("### "):
            story.append(Paragraph(p.replace("### ", ""), heading_style))
        else:
            story.append(Paragraph(p, body_style))
        story.append(Spacer(1, 4))

    doc.build(story)

def seed_database(app):
    """Seed users, subjects, allocations, sample question papers, model answers, and student scripts."""
    with app.app_context():
        db.create_all()

        # 1. Admin
        admin = User.query.filter((User.username == 'exam.admin') | (User.role == 'admin')).first()
        if not admin:
            admin = User(
                username='exam.admin',
                name='Examination Administrator',
                email='exam.admin@smartgrade.edu',
                role='admin',
                department='Examination Controller'
            )
            admin.set_password('bceoffice@2026')
            db.session.add(admin)
        else:
            admin.username = 'exam.admin'
            admin.name = 'Examination Administrator'
            admin.email = 'exam.admin@smartgrade.edu'
            admin.set_password('bceoffice@2026')

        # 2. 10 Teachers with Individual Passwords (issued by Admin)
        teachers_data = [
            ("prof.savitha", "Prof. Savitha", "savitha@smartgrade.edu", "Machine Learning & AI", "Savitha@Eval2026"),
            ("prof.ramesh", "Prof. Ramesh", "ramesh@smartgrade.edu", "Data Engineering", "Ramesh@Eval2026"),
            ("prof.priya", "Prof. Priya", "priya@smartgrade.edu", "Systems & Networks", "Priya@Eval2026"),
            ("prof.rajesh", "Prof. Rajesh", "rajesh@smartgrade.edu", "Software Architecture", "Rajesh@Eval2026"),
            ("prof.ananya", "Prof. Ananya", "ananya@smartgrade.edu", "Information Security", "Ananya@Eval2026"),
            ("prof.suresh", "Prof. Suresh", "suresh@smartgrade.edu", "Operating Systems", "Suresh@Eval2026"),
            ("prof.meera", "Prof. Meera", "meera@smartgrade.edu", "Database Systems", "Meera@Eval2026"),
            ("prof.karthik", "Prof. Karthik", "karthik@smartgrade.edu", "Computer Networks", "Karthik@Eval2026"),
            ("prof.deepa", "Prof. Deepa", "deepa@smartgrade.edu", "Artificial Intelligence", "Deepa@Eval2026"),
            ("prof.vikram", "Prof. Vikram", "vikram@smartgrade.edu", "Cyber Security & Cryptography", "Vikram@Eval2026")
        ]

        teacher_objs = {}
        for username, name, email, dept, pwd in teachers_data:
            teacher = User.query.filter_by(username=username).first()
            is_admin_set = (username == 'prof.savitha')
            if not teacher:
                teacher = User(
                    username=username,
                    name=name,
                    email=email,
                    role='teacher',
                    department=dept,
                    password_set_by_admin=is_admin_set,
                    assigned_password=pwd if is_admin_set else None
                )
                teacher.set_password(pwd, by_admin=is_admin_set)
                db.session.add(teacher)
            else:
                teacher.password_set_by_admin = is_admin_set
                teacher.assigned_password = pwd if is_admin_set else None
                teacher.set_password(pwd, by_admin=is_admin_set)
            teacher_objs[username] = teacher

        # 3. 7 Descriptive Subjects
        subjects_data = [
            ("CS601", "Machine Learning", "Principles of Supervised, Unsupervised learning, Optimization, and Generalization."),
            ("CS602", "DBMS", "Relational database design, Normalization, ACID transactions, and Indexing architectures."),
            ("CS603", "Operating Systems", "Process scheduling, Memory paging, Deadlock avoidance, and File systems."),
            ("CS604", "Computer Networks", "OSI/TCP-IP protocols, Routing algorithms, Congestion control, and Network security."),
            ("CS605", "Software Engineering", "Agile methodologies, Software design patterns, CI/CD, and Verification testing."),
            ("CS606", "Artificial Intelligence", "State space search, Heuristic algorithms, Knowledge representation, and Expert systems."),
            ("CS607", "Cyber Security", "Cryptography, Public Key Infrastructure, Authentication, and Threat mitigation.")
        ]

        subject_objs = {}
        for code, name, desc in subjects_data:
            subject = Subject.query.filter_by(code=code).first()
            if not subject:
                subject = Subject(code=code, name=name, description=desc)
                db.session.add(subject)
            subject_objs[name] = subject

        db.session.commit()

        # 4. Teacher Subject Allocations
        # Access Isolation Setup:
        # Prof. Savitha -> Machine Learning, Artificial Intelligence
        # Prof. Ramesh -> DBMS
        # Prof. Priya -> Operating Systems, Computer Networks
        # Prof. Rajesh -> Software Engineering
        # Prof. Ananya -> Cyber Security, Machine Learning
        # Prof. Suresh -> Operating Systems
        # Prof. Meera -> DBMS, Software Engineering
        # Prof. Karthik -> Computer Networks
        # Prof. Deepa -> Artificial Intelligence
        # Prof. Vikram -> Cyber Security
        allocations_map = [
            ("prof.savitha", ["Machine Learning", "Artificial Intelligence"]),
            ("prof.ramesh", ["DBMS"]),
            ("prof.priya", ["Operating Systems", "Computer Networks"]),
            ("prof.rajesh", ["Software Engineering"]),
            ("prof.ananya", ["Cyber Security", "Machine Learning"]),
            ("prof.suresh", ["Operating Systems"]),
            ("prof.meera", ["DBMS", "Software Engineering"]),
            ("prof.karthik", ["Computer Networks"]),
            ("prof.deepa", ["Artificial Intelligence"]),
            ("prof.vikram", ["Cyber Security"])
        ]

        for username, sub_names in allocations_map:
            teacher = User.query.filter_by(username=username).first()
            for sname in sub_names:
                subj = Subject.query.filter_by(name=sname).first()
                if teacher and subj:
                    existing = TeacherSubject.query.filter_by(teacher_id=teacher.id, subject_id=subj.id).first()
                    if not existing:
                        alloc = TeacherSubject(teacher_id=teacher.id, subject_id=subj.id, academic_year='2026-2027', semester='Sem 6')
                        db.session.add(alloc)

        db.session.commit()

        # 5. Base directories
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        qp_dir = os.path.join(base_dir, 'data', 'uploads', 'question_papers')
        ma_dir = os.path.join(base_dir, 'data', 'uploads', 'model_answers')
        ss_dir = os.path.join(base_dir, 'data', 'uploads', 'student_scripts')
        os.makedirs(qp_dir, exist_ok=True)
        os.makedirs(ma_dir, exist_ok=True)
        os.makedirs(ss_dir, exist_ok=True)

        # 6. Sample Question Papers and Model Answers
        # Machine Learning QP & MA
        ml_subj = subject_objs["Machine Learning"]
        ml_qp_path = os.path.join(qp_dir, 'CS601_ML_Midterm_QP.pdf')
        if not os.path.exists(ml_qp_path):
            create_pdf(
                ml_qp_path,
                "Department of Computer Science & Engineering",
                "Course: CS601 Machine Learning | Max Marks: 50 | Time: 2 Hours",
                [
                    "### Question 1 (15 Marks)",
                    "Differentiate between Supervised and Unsupervised Learning with suitable real-world applications. Explain the role of labeled datasets.",
                    "### Question 2 (15 Marks)",
                    "Elaborate on the Bias-Variance Tradeoff in machine learning models. How do underfitting and overfitting relate to model complexity?",
                    "### Question 3 (20 Marks)",
                    "Explain Gradient Descent optimization algorithm. Formulate the weight update rule and discuss the significance of the learning rate and regularization techniques."
                ]
            )

        ml_qp_obj = QuestionPaper.query.filter_by(title="CS601 Machine Learning Midterm Question Paper").first()
        if not ml_qp_obj:
            ml_qp_obj = QuestionPaper(
                subject_id=ml_subj.id,
                title="CS601 Machine Learning Midterm Question Paper",
                file_path=ml_qp_path,
                file_name="CS601_ML_Midterm_QP.pdf",
                extracted_text=(
                    "### Question 1 (15 Marks)\n"
                    "Differentiate between Supervised and Unsupervised Learning with suitable real-world applications. Explain the role of labeled datasets.\n\n"
                    "### Question 2 (15 Marks)\n"
                    "Elaborate on the Bias-Variance Tradeoff in machine learning models. How do underfitting and overfitting relate to model complexity?\n\n"
                    "### Question 3 (20 Marks)\n"
                    "Explain Gradient Descent optimization algorithm. Formulate the weight update rule and discuss the significance of the learning rate and regularization techniques."
                ),
                uploaded_by=admin.id
            )
            db.session.add(ml_qp_obj)

        ml_ma_path = os.path.join(ma_dir, 'CS601_ML_Model_Answer.pdf')
        ml_ma_text = (
            "### Question 1 Model Answer (15 Marks)\n"
            "Supervised Learning trains algorithms using labeled datasets where inputs map directly to known ground-truth targets (e.g., linear regression, support vector machines, random forests for classification and regression tasks). Unsupervised Learning discovers hidden intrinsic patterns, underlying cluster geometry, and latent structures from unlabeled data without target labels (e.g., K-Means clustering, Principal Component Analysis dimensionality reduction).\n\n"
            "### Question 2 Model Answer (15 Marks)\n"
            "Bias-Variance Tradeoff represents the fundamental tension in statistical learning. Bias is the error resulting from overly simplistic assumptions in the learning algorithm, leading to underfitting where the model fails to capture essential patterns. Variance is the error stemming from hypersensitivity to small fluctuations and noise in the training set, leading to overfitting where the model memorizes training noise and fails to generalize to unseen test data. Total expected prediction error is decomposed into Bias Squared + Variance + Irreducible Error. Optimal model complexity strikes a balanced sweet spot minimizing generalization error.\n\n"
            "### Question 3 Model Answer (20 Marks)\n"
            "Gradient Descent is an iterative first-order optimization algorithm utilized to minimize a convex differentiable loss function J(theta). The parameters are updated in the direction of steepest descent, defined by the negative gradient: theta := theta - alpha * grad(J(theta)), where alpha represents the learning rate hyperparameter. An excessively high learning rate causes divergence or oscillation, whereas too small a rate leads to sluggish convergence. Overfitting is effectively countered by L1 (Lasso) and L2 (Ridge) regularization penalties, dropout in deep neural architectures, early stopping on validation loss, and robust cross-validation."
        )
        if not os.path.exists(ml_ma_path):
            create_pdf(
                ml_ma_path,
                "Model Answer & Benchmark Evaluation Rubric",
                "Course: CS601 Machine Learning | Department of CSE",
                [
                    "### Canonical Model Answer",
                    ml_ma_text,
                    "### Core Evaluation Keywords",
                    "Supervised learning, Unsupervised learning, Labeled dataset, Classification, Regression, Clustering, PCA, Bias-Variance tradeoff, Underfitting, Overfitting, Model complexity, Generalization error, Gradient descent, Negative gradient, Learning rate alpha, Loss function, Regularization L1 L2, Cross-validation."
                ]
            )

        ml_ma_obj = ModelAnswer.query.filter_by(title="CS601 Machine Learning Standard Model Answer").first()
        if not ml_ma_obj:
            ml_ma_obj = ModelAnswer(
                subject_id=ml_subj.id,
                title="CS601 Machine Learning Standard Model Answer",
                file_path=ml_ma_path,
                file_name="CS601_ML_Model_Answer.pdf",
                extracted_text=ml_ma_text,
                key_concepts="Supervised learning, Unsupervised learning, Labeled dataset, Bias-Variance tradeoff, Underfitting, Overfitting, Model complexity, Generalization error, Gradient descent, Learning rate, Regularization",
                uploaded_by=admin.id
            )
            db.session.add(ml_ma_obj)

        # DBMS QP & MA
        dbms_subj = subject_objs["DBMS"]
        dbms_qp_path = os.path.join(qp_dir, 'CS602_DBMS_Midterm_QP.pdf')
        if not os.path.exists(dbms_qp_path):
            create_pdf(
                dbms_qp_path,
                "Department of Computer Science & Engineering",
                "Course: CS602 Database Management Systems | Max Marks: 50 | Time: 2 Hours",
                [
                    "### Question 1 (15 Marks)",
                    "Explain the ACID properties of a Database Management System with examples illustrating rollback and recovery.",
                    "### Question 2 (20 Marks)",
                    "Explain Normalization from 1NF to BCNF with functional dependencies and anomaly prevention.",
                    "### Question 3 (15 Marks)",
                    "Explain B+ Tree indexing and how it enhances range search performance over hash indexes."
                ]
            )
        dbms_qp_obj = QuestionPaper.query.filter_by(title="CS602 DBMS Midterm Question Paper").first()
        if not dbms_qp_obj:
            dbms_qp_obj = QuestionPaper(
                subject_id=dbms_subj.id,
                title="CS602 DBMS Midterm Question Paper",
                file_path=dbms_qp_path,
                file_name="CS602_DBMS_Midterm_QP.pdf",
                extracted_text=(
                    "### Question 1 (15 Marks)\n"
                    "Explain the ACID properties of a Database Management System with examples illustrating rollback and recovery.\n\n"
                    "### Question 2 (20 Marks)\n"
                    "Explain Normalization from 1NF to BCNF with functional dependencies and anomaly prevention.\n\n"
                    "### Question 3 (15 Marks)\n"
                    "Explain B+ Tree indexing and how it enhances range search performance over hash indexes."
                ),
                uploaded_by=admin.id
            )
            db.session.add(dbms_qp_obj)

        dbms_ma_path = os.path.join(ma_dir, 'CS602_DBMS_Model_Answer.pdf')
        dbms_ma_text = (
            "### Question 1 Model Answer (15 Marks)\n"
            "ACID Properties ensure transaction reliability. Atomicity guarantees all-or-nothing execution where aborted transactions are rolled back via write-ahead logging (WAL). Consistency preserves database invariants and constraints before and after execution. Isolation ensures concurrent transactions execute without interference using concurrency control like Two-Phase Locking (2PL) or MVCC. Durability guarantees that committed modifications persist permanently even across power failures or system crashes.\n\n"
            "### Question 2 Model Answer (20 Marks)\n"
            "Normalization eliminates data redundancy and update/deletion anomalies. 1NF mandates atomic attribute values without repeating groups. 2NF requires 1NF and no partial dependencies (every non-prime attribute is fully functionally dependent on candidate keys). 3NF requires 2NF and no transitive dependencies. BCNF (Boyce-Codd) strictly requires that for every non-trivial functional dependency X -> Y, X must be a superkey.\n\n"
            "### Question 3 Model Answer (15 Marks)\n"
            "B+ Tree Indexing is a self-balancing multi-level search tree where all data records/pointers are stored strictly in leaf nodes linked sequentially. This design guarantees O(log N) search, insertion, and deletion while enabling highly efficient disk block reads and sequential range queries, unlike hash indexing which only supports equality lookups."
        )
        if not os.path.exists(dbms_ma_path):
            create_pdf(
                dbms_ma_path,
                "Model Answer & Benchmark Evaluation Rubric",
                "Course: CS602 Database Management Systems | Department of CSE",
                [
                    "### Canonical Model Answer",
                    dbms_ma_text,
                    "### Core Evaluation Keywords",
                    "ACID properties, Atomicity, Consistency, Isolation, Durability, Rollback, Write-Ahead Logging, Two-Phase Locking, Normalization, 1NF atomic, 2NF partial dependency, 3NF transitive dependency, BCNF superkey, B+ Tree indexing, Range query, Multi-level balanced tree."
                ]
            )
        dbms_ma_obj = ModelAnswer.query.filter_by(title="CS602 DBMS Standard Model Answer").first()
        if not dbms_ma_obj:
            dbms_ma_obj = ModelAnswer(
                subject_id=dbms_subj.id,
                title="CS602 DBMS Standard Model Answer",
                file_path=dbms_ma_path,
                file_name="CS602_DBMS_Model_Answer.pdf",
                extracted_text=dbms_ma_text,
                key_concepts="ACID properties, Atomicity, Consistency, Isolation, Durability, Normalization, 1NF, 2NF, 3NF, BCNF, B+ Tree indexing, Range query",
                uploaded_by=admin.id
            )
            db.session.add(dbms_ma_obj)

        db.session.commit()

        # 7. Pre-seed Realistic Demonstration Student Scripts
        # High quality, medium quality, average quality, poor quality across ML and DBMS
        student_demo_scripts = [
            # Machine Learning Scripts
            {
                "usn": "1BB21CS001",
                "name": "Aditya Sharma",
                "subject": ml_subj,
                "file_name": "1BB21CS001_Aditya_Sharma_ML.pdf",
                "quality": "excellent",
                "content": [
                    "### Section 1: Supervised vs Unsupervised Learning",
                    "Supervised learning algorithms are provided with pairs of input features and corresponding ground truth target labels. The algorithm aims to minimize loss by learning a mapping function f(X) -> Y. Prominent examples include Linear Regression, Logistic Regression, Random Forest, and Support Vector Machines (SVM). In contrast, Unsupervised Learning algorithms process unlabeled inputs without supervision. The objective is to identify internal clusters, probability density distributions, or latent dimensionality representations. Classic applications include K-Means customer segmentation, Hierarchical clustering, and Principal Component Analysis (PCA).",
                    "### Section 2: Bias-Variance Tradeoff & Model Complexity",
                    "The Bias-Variance tradeoff governs model generalization. High bias occurs when the model relies on over-simplified assumptions (underfitting), failing to capture the underlying data patterns even on the training set. High variance occurs when the model is excessively complex and over-parameterized (overfitting), capturing noise and random variations rather than generalizable relationships. Total error equals Bias^2 + Variance + Irreducible error. Optimal complexity strikes an equilibrium point where generalization error on unseen validation data is minimized.",
                    "### Section 3: Gradient Descent and Regularization",
                    "Gradient Descent is a fundamental iterative optimization method to find the local/global minimum of a convex cost function. The parameter update rule is theta := theta - alpha * grad(J(theta)). The hyperparameter alpha denotes the learning rate: if alpha is excessively large, oscillations and divergence occur; if alpha is too small, convergence takes excessive epochs. To mitigate overfitting, L2 regularization (Ridge) adds a squared weight magnitude penalty to penalize large weights, while L1 regularization (Lasso) promotes sparsity. Validation monitoring and early stopping further ensure robust model training."
                ]
            },
            {
                "usn": "1BB21CS002",
                "name": "Bhavana Rao",
                "subject": ml_subj,
                "file_name": "1BB21CS002_Bhavana_Rao_ML.pdf",
                "quality": "good",
                "content": [
                    "### Section 1: Supervised vs Unsupervised Learning",
                    "Supervised learning uses labeled training datasets where input is paired with target outputs like classification classes or numerical values in regression. Examples are SVM and Decision Trees. Unsupervised learning has no labels provided and works on finding patterns in data such as grouping similar points using K-Means clustering or reducing features with PCA.",
                    "### Section 2: Bias-Variance Tradeoff",
                    "Bias represents errors from simple models that underfit the training data. Variance represents the sensitivity to training data noise, which causes overfitting when models become too deep or complex. The tradeoff means balancing bias and variance so the model generalizes well on test datasets without overfitting.",
                    "### Section 3: Gradient Descent & Regularization",
                    "Gradient descent updates weights step by step using the negative derivative of the loss function multiplied by learning rate alpha. Proper learning rate is needed so steps are not too big or too slow. Regularization methods like L1 and L2 help keep weights controlled to prevent overfitting."
                ]
            },
            {
                "usn": "1BB21CS003",
                "name": "Chirag Patel",
                "subject": ml_subj,
                "file_name": "1BB21CS003_Chirag_Patel_ML.pdf",
                "quality": "average",
                "content": [
                    "### Section 1: Supervised and Unsupervised Learning",
                    "Supervised learning has labels in the dataset for training like regression and classification. Unsupervised learning has unlabelled data and looks for clusters like K-means.",
                    "### Section 2: Bias and Variance",
                    "Bias is when model is simple and cannot learn well, called underfitting. Variance is when model memorizes training data and has overfitting. We need to balance them.",
                    "### Section 3: Gradient Descent",
                    "Gradient descent is an algorithm to reduce errors by changing weights. Learning rate decides how fast weights change. Regularization helps stop overfitting."
                ]
            },
            {
                "usn": "1BB21CS004",
                "name": "Divya Nair",
                "subject": ml_subj,
                "file_name": "1BB21CS004_Divya_Nair_ML.pdf",
                "quality": "poor",
                "content": [
                    "### Section 1: Answers",
                    "Machine learning is of two types: supervised and unsupervised. Supervised has output and unsupervised has no output.",
                    "### Section 2: Bias and Variance",
                    "Bias and variance are two types of errors in models.",
                    "### Section 3: Optimization",
                    "Gradient descent is used in machine learning for training models with learning rates."
                ]
            },
            # DBMS Scripts
            {
                "usn": "1BB21CS005",
                "name": "Eshan Gupta",
                "subject": dbms_subj,
                "file_name": "1BB21CS005_Eshan_Gupta_DBMS.pdf",
                "quality": "excellent",
                "content": [
                    "### Section 1: ACID Properties",
                    "ACID stands for Atomicity, Consistency, Isolation, and Durability. Atomicity ensures all operations in a transaction succeed or all fail with rollback. Consistency maintains database integrity constraints. Isolation ensures concurrent transactions do not interfere with each other using locking protocols like 2PL. Durability guarantees that committed data remains intact through logging mechanisms like WAL.",
                    "### Section 2: Normalization (1NF to BCNF)",
                    "1NF requires atomic values in all fields. 2NF removes partial functional dependencies where non-prime attributes depend on a subset of candidate keys. 3NF removes transitive dependencies where non-prime attributes depend on other non-prime attributes. BCNF requires that in every functional dependency X -> Y, X must be a superkey.",
                    "### Section 3: B+ Tree Indexing",
                    "B+ trees are balanced search trees where internal nodes store keys for routing and leaf nodes store actual record pointers connected by a doubly linked list. This allows efficient O(log N) lookups as well as fast range queries across leaves."
                ]
            },
            {
                "usn": "1BB21CS006",
                "name": "Farhan Ali",
                "subject": dbms_subj,
                "file_name": "1BB21CS006_Farhan_Ali_DBMS.pdf",
                "quality": "good",
                "content": [
                    "### Section 1: ACID Properties",
                    "ACID properties are Atomicity, Consistency, Isolation, and Durability. Atomicity means all-or-nothing transaction. Consistency keeps the DB valid. Isolation manages concurrency. Durability saves committed data permanently.",
                    "### Section 2: Normalization",
                    "Normalization avoids redundancy. 1NF has atomic columns. 2NF removes partial dependency. 3NF removes transitive dependency. BCNF ensures determinator is always a candidate key.",
                    "### Section 3: Indexing",
                    "B+ trees have all values in leaf nodes with pointers between them, making range queries fast."
                ]
            }
        ]

        for sdata in student_demo_scripts:
            pdf_path = os.path.join(ss_dir, sdata["file_name"])
            if not os.path.exists(pdf_path):
                create_pdf(
                    pdf_path,
                    f"Student Examination Answer Script - {sdata['subject'].name}",
                    f"USN: {sdata['usn']} | Name: {sdata['name']} | Subject: {sdata['subject'].code}",
                    sdata["content"]
                )

            extracted_text = " ".join([p.replace("### ", "") for p in sdata["content"]])
            script_obj = StudentScript.query.filter_by(usn=sdata["usn"], subject_id=sdata["subject"].id).first()
            if not script_obj:
                script_obj = StudentScript(
                    usn=sdata["usn"],
                    student_name=sdata["name"],
                    subject_id=sdata["subject"].id,
                    file_path=pdf_path,
                    file_name=sdata["file_name"],
                    extracted_text=extracted_text,
                    status='Pending'
                )
                db.session.add(script_obj)

        db.session.commit()
        print("Database seeded successfully with 10 teachers, 7 subjects, allocations, and demonstration scripts!")

if __name__ == '__main__':
    from flask import Flask
    app = Flask(__name__)
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    data_dir = os.path.join(base_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)
    db_path = os.path.join(data_dir, 'app.db').replace('\\', '/')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    seed_database(app)
