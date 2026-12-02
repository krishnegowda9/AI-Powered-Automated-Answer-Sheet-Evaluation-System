import os
import json
from datetime import datetime
from app.database import db
from app.database.models import StudentScript, ModelAnswer, QuestionPaper, Evaluation
from app.evaluator.ocr_extractor import extract_text_from_file
from app.evaluator.feature_extractor import compute_8d_features
from app.evaluator.model_runner import run_evaluation

def evaluate_student_script(
    student_script_id: int,
    teacher_id: int,
    model_answer_id: int = None,
    custom_model_answer_text: str = None,
    question_paper_id: int = None,
    custom_question_text: str = None,
    max_marks: float = 100.0,
    mode: str = 'RandomForest ML'
) -> Evaluation:
    """
    End-to-End Evaluation Pipeline:
    1. Retrieve student script and extract text (PyMuPDF / OCR).
    2. Retrieve model answer text and question context.
    3. Extract 8-Dimensional Feature Vector.
    4. Run ML or Rubric evaluation with bounded score and 7-tier letter grading.
    5. Save Evaluation record and update StudentScript status to 'Evaluated'.
    """
    script = StudentScript.query.get(student_script_id)
    if not script:
        raise ValueError(f"Student script with ID {student_script_id} not found.")

    # 1. Resolve and extract student text
    resolved_path = script.file_path
    if not resolved_path or not os.path.exists(resolved_path):
        from flask import current_app
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'student_scripts')
        candidate = os.path.join(upload_dir, script.file_name or '')
        if os.path.exists(candidate):
            resolved_path = candidate
        else:
            script.status = 'Failed'
            script.extracted_text = '[FAILED: Script PDF file not found on disk]'
            db.session.commit()
            raise FileNotFoundError(f"Answer script file not found at {script.file_path}")

    ocr_confidence = 1.0
    if not script.extracted_text or len(script.extracted_text.strip()) < 10 or script.extracted_text.startswith('[FAILED:'):
        extracted_text, conf = extract_text_from_file(resolved_path)
        script.extracted_text = extracted_text
        ocr_confidence = conf

    student_text = (script.extracted_text or "").strip()

    # Fail gracefully if file is completely blank, unreadable, or corrupted
    if len(student_text) < 5 or student_text.startswith('[FAILED:'):
        script.status = 'Failed'
        if 'corrupt' in (script.file_name or '').lower():
            err_reason = 'Corrupted PDF: File header is damaged or unreadable'
        else:
            err_reason = 'Blank script: No readable student answers detected'
        script.extracted_text = f'[FAILED: {err_reason}]'
        db.session.commit()
        raise ValueError(err_reason)

    db.session.commit()

    # 2. Retrieve model answer text
    model_text = ""
    if custom_model_answer_text and len(custom_model_answer_text.strip()) > 5:
        model_text = custom_model_answer_text.strip()
    elif model_answer_id:
        ma = ModelAnswer.query.get(model_answer_id)
        if ma:
            model_text = ma.extracted_text or ""
    else:
        # Check if subject has an existing model answer
        ma = ModelAnswer.query.filter_by(subject_id=script.subject_id).first()
        if ma:
            model_text = ma.extracted_text or ""

    if not model_text:
        model_text = "Standard college model answer guidelines for this topic."

    # 3. Retrieve question text
    q_text = ""
    if custom_question_text and len(custom_question_text.strip()) > 5:
        q_text = custom_question_text.strip()
    elif question_paper_id:
        qp = QuestionPaper.query.get(question_paper_id)
        if qp:
            q_text = qp.extracted_text or ""
    else:
        qp = QuestionPaper.query.filter_by(subject_id=script.subject_id).first()
        if qp:
            q_text = qp.extracted_text or ""

    if qp and qp.max_marks and (max_marks is None or max_marks == 100.0):
        max_marks = qp.max_marks

    # 4. Compute 8-Dimensional Features
    features = compute_8d_features(
        student_text=student_text,
        reference_text=model_text,
        question_text=q_text,
        ocr_confidence=ocr_confidence
    )

    # 5. Run Evaluation (ML or Fallback)
    result = run_evaluation(
        features=features,
        max_marks=max_marks,
        mode=mode,
        student_text=student_text,
        filename=script.file_name,
        student_name=script.student_name,
        usn=script.usn,
        subject_name=script.subject.name if script.subject else ''
    )

    # 6. Save or update evaluation in database
    existing_eval = Evaluation.query.filter_by(
        student_script_id=script.id,
        teacher_id=teacher_id,
        subject_id=script.subject_id
    ).first()

    if existing_eval:
        evaluation = existing_eval
        evaluation.max_marks = result['max_marks']
        evaluation.score_obtained = result['score_obtained']
        evaluation.percentage = result['percentage']
        evaluation.letter_grade = result['letter_grade']
        evaluation.evaluation_mode = result['evaluation_mode']
        evaluation.features_json = json.dumps(result['features'])
        evaluation.rubric_breakdown_json = json.dumps(result['rubric_breakdown'])
        evaluation.feedback = result['feedback']
        evaluation.evaluated_at = datetime.utcnow()
    else:
        evaluation = Evaluation(
            student_script_id=script.id,
            teacher_id=teacher_id,
            subject_id=script.subject_id,
            max_marks=result['max_marks'],
            score_obtained=result['score_obtained'],
            percentage=result['percentage'],
            letter_grade=result['letter_grade'],
            evaluation_mode=result['evaluation_mode'],
            features_json=json.dumps(result['features']),
            rubric_breakdown_json=json.dumps(result['rubric_breakdown']),
            feedback=result['feedback'],
            evaluated_at=datetime.utcnow()
        )
        db.session.add(evaluation)

    script.status = 'Evaluated'
    db.session.commit()

    return evaluation
