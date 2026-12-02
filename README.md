# 🎓 AI Powered Automated AnswerSheet Evaluation System
> **An Intelligent, Offline-First End-to-End Automated Answer Sheet Assessment & Scoring Platform**  
> *Smarter Evaluation. Faster Results. Meaningful Feedback.*

---

## 📌 1. Project Overview

**AI Powered Automated AnswerSheet Evaluation System** is a production-ready, privacy-preserving automated evaluation platform engineered for universities, colleges, and examination boards. It automatically evaluates both **digital/typed** and **scanned handwritten** student answer scripts against official benchmark model answers.

The system uses an **8-dimensional multi-signal evaluation pipeline** combining:
- **Computer Vision & Hybrid OCR** (PyMuPDF high-fidelity text extraction with Tesseract OCR / EasyOCR fallbacks)
- **Dense Semantic Vector Embeddings** (Sentence-BERT `all-MiniLM-L6-v2`, 384-dimensional cosine similarity)
- **Natural Language Processing** (N-gram key concept coverage, length ratios, keyword density)
- **Supervised Machine Learning Regression** (Calibrated Scikit-Learn Random Forest Regressor, $R^2 = 0.9756$)
- **Automated Individual Feedback Generation** (Personalized, student-friendly diagnostic reports with 7-tier academic letter grades)

---

## 🏛️ 2. Core Governance & Security Architecture

1. **🔒 100% Local & Offline Privacy Guarantee**:
   - Zero external cloud APIs, zero third-party data transmission. All OCR, embeddings, and scoring models run locally on the host server to protect confidential exam scripts and student data.

2. **🛡️ Institutional Authorization Key (2-Factor COE Master Token)**:
   - High-stakes administrative functions require a confidential **Institutional Authorization Key** (`INSTSECURE@2026`) issued by the Office of the Principal/Dean to the Controller of Examinations (COE).

3. **👥 Strict Teacher Workload Isolation**:
   - Teachers can only access and evaluate student answer scripts for subjects officially allocated to them by the Administrator.
   - Cross-subject access and cross-teacher script tampering are strictly prohibited at the database query level.

4. **🔑 Centralized Credential Management**:
   - Public self-registration is permanently disabled.
   - All educator accounts and initial/reset passwords are administered centrally by the Controller of Examinations.

---

## 🌐 3. Portal Roles & Default Credentials

| Portal | URL Route | Identifier / Username | Password | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **👑 Administrator Console** | `/login` or `/admin/login` | `exam.admin` | `bceoffice@2026` | Requires Key: `INSTSECURE@2026` |
| **👨‍🏫 Teacher Evaluation Portal** | `/login` or `/teacher/login` | `prof.savitha` | `Teacher@123` | Evaluator for *Machine Learning* |
| **👨‍🏫 Teacher Evaluation Portal** | `/login` or `/teacher/login` | `prof.ramesh` | `Teacher@123` | Evaluator for *DBMS* |
| **👨‍🏫 Teacher Evaluation Portal** | `/login` or `/teacher/login` | `prof.suresh` | `Teacher@123` | Evaluator for *Operating System* |
| **🎓 Student Verification Portal** | `/student/lookup` | Enter USN (e.g. `1BB21AI001`) | N/A | Secured with Server-Side CAPTCHA |

---

## 📚 4. Seven Curriculum Subjects & Demonstration Dataset

The project includes an end-to-end curriculum dataset across **7 Core Engineering Subjects**:

| # | Subject Name | Subject Code | Questions | Total Marks | Benchmark Answers | Clean Test Scripts |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | **Machine Learning** | `CS601` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| 2 | **Database Management Systems** | `CS602` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| 3 | **Operating System** | `CS603` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| 4 | **Computer Networks** | `CS604` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| 5 | **Software Engineering** | `CS605` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| 6 | **Artificial Intelligence** | `CS606` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| 7 | **Cyber Security** | `CS607` | 10 (10M each) | 100 Marks | 10 Model Answers with Marks | **30 Student PDFs** + Pre-packaged ZIP |
| **Total** | **7 Subjects** | &mdash; | **70 Questions** | **700 Marks** | **7 Model Answer PDFs** | **210 Student Script PDFs (7 ZIPs)** |

### Demonstration Dataset Location (`D:\MPTDS\`):
All evaluation test scripts are cleanly organized with standardized student names and USNs:
- **Path**: `D:\MPTDS\`
- **Script Naming Convention**: `01_1BB21AI001_Aarav_Sharma.pdf` through `30_1BB21AI030_Pallavi_Mehta.pdf`
- **1-Click Batch Upload Archives**: Each subject folder contains a ready-to-upload ZIP (`<Subject>_30_Student_Scripts.zip`)
- **Index Reference**: `D:\MPTDS\INDEX_MPTDS.md`

---

## ⚙️ 5. Evaluation Pipeline & Grading Scale

```
[Student Answer Script (PDF)]
            │
            ▼
┌─────────────────────────┐
│ 1. PDF Ingestion Engine │  ── High-fidelity digital text extraction with OCR fallback
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 2. Hybrid OCR Engine    │  ── Bilateral filtering & OCR extraction (Tesseract + EasyOCR)
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 3. Text Preprocessing   │  ── Text normalization, academic term preservation & stopword cleansing
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 4. SBERT Vector Match   │  ── 384-dimensional dense semantic embeddings & cosine similarity
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 5. NLP Concept Coverage │  ── N-gram key phrase coverage, TF-IDF alignment & length ratio
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 6. 8-D Feature Assembly │  ── Semantic, keyword, length, density & OCR confidence vector
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 7. Ensemble Regressor   │  ── Calibrated Random Forest regression model with rubric validation
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│ 8. Letter Grade & Report│  ── 7-tier letter grade (A+ to F) + Individual qualitative feedback
└─────────────────────────┘
```

### Complete System Workflow (End to End)

1. **Start the application**: Run `python run.py`. The application creates the SQLite tables and seeds the initial accounts and data when the database has not yet been initialized.
2. **Set up faculty and access**: The administrator signs in, creates or manages teacher accounts, and allocates subjects to faculty. Student scripts can also be ingested from the admin console and distributed to allocated teachers.
3. **Prepare a subject for evaluation**: An allocated teacher opens the subject dashboard and uploads the question paper and model-answer PDF. The application extracts their text for use as evaluation context.
4. **Upload student answer scripts**: The teacher uploads one or more PDF scripts, or a ZIP archive of PDFs. The system extracts the PDFs, identifies student details from filenames where possible, stores the files under `data/uploads/`, and adds the scripts to the subject queue as pending.
5. **Evaluate scripts**: The teacher evaluates an individual script or runs a batch for their allocated subject. The evaluation pipeline extracts the student's answer text, compares it with the subject's model answer and question context, builds the evaluation features, and calculates marks, percentage, grade, rubric details, and feedback.
6. **Review results**: Evaluation records are saved in the SQLite database and the script status is updated. Teachers can review results and reports from their dashboard.
7. **Look up a student result**: The student opens `/student/lookup`, enters their USN and subject, and completes the CAPTCHA. Once the script has been evaluated, the portal displays the score, grade, and feedback; a result scorecard can also be downloaded.

```mermaid
flowchart TD
    A(["Start application"]) --> B[("Initialize database")]
    B --> C["Admin signs in"]
    C --> D["Manage teachers and allocate subjects"]
    D --> E["Teacher signs in"]
    E --> F{"Subject allocated?"}

    F -- No --> G["Access denied"]
    F -- Yes --> H["Upload question paper and model answer"]
    H --> I["Upload student answer PDFs or ZIP"]
    I --> J["Extract PDFs and identify student details"]
    J --> K["Save scripts in the pending queue"]
    D -. Optional: ingest scripts .-> K
    K --> L["Teacher starts individual or batch evaluation"]
    L --> M["Extract student answer text"]
    M --> N["Compare answers and calculate evaluation features"]
    N --> O["Calculate marks, grade, rubric, and feedback"]
    O --> P["Save evaluation and mark script Evaluated"]
    P --> Q["Teacher reviews results"]

    P --> R["Student enters USN, subject, and CAPTCHA"]
    R --> S{"Matching script found?"}
    S -- No --> T["Show not-found message"]
    S -- Yes --> U{"Evaluation complete?"}
    U -- No --> V["Show pending status"]
    U -- Yes --> W["Display score, grade, and feedback"]
    W --> X["Download scorecard"]

    classDef setup fill:#dbeafe,stroke:#2563eb,color:#172554,stroke-width:2px
    classDef admin fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:2px
    classDef teacher fill:#cffafe,stroke:#0891b2,color:#164e63,stroke-width:2px
    classDef process fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px
    classDef storage fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:2px
    classDef student fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2px
    classDef issue fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px

    class A,B setup
    class C,D admin
    class E,F,H,I,J,K,L,Q teacher
    class M,N,O process
    class P storage
    class R,S,U,W,X student
    class G,T,V issue
```

### Academic 7-Tier Grading Scale:

| Grade | Percentage Range | Classification | Description |
| :---: | :---: | :---: | :--- |
| **A+** | **$\ge 90.0\%$** | **Outstanding** | Complete mastery of all concepts, thorough explanations, and accurate terminology. |
| **A** | **$80.0\% - 89.9\%$** | **Very Good** | Strong understanding of subject matter with well-organized, comprehensive answers. |
| **B+** | **$70.0\% - 79.9\%$** | **Good** | Commendable attempt with solid understanding of core theoretical mechanisms. |
| **B** | **$60.0\% - 69.9\%$** | **Above Average** | Satisfactory understanding, but lacks depth in secondary points and examples. |
| **C** | **$50.0\% - 59.9\%$** | **Average** | Basic understanding present, but answers are brief and missing detailed steps. |
| **P** | **$40.0\% - 49.9\%$** | **Pass** | Meets minimum threshold passing criteria; requires revision of core topics. |
| **F** | **$< 40.0\%$** | **Fail** | Incomplete answers, fundamental conceptual errors, and missing key definitions. |

---

## 💬 6. Individualized Student Feedback Engine

Rather than generic identical feedback, the platform generates **unique, student-specific feedback reports**:
1. **Student Personalization**: Directly addresses the student by name and references their USN and subject.
2. **5-Criteria Rubric Breakdown**:
   - *Understanding of Concepts* (30%)
   - *Answer Completeness* (25%)
   - *Subject Keywords & Terms* (20%)
   - *Relevance to Questions* (15%)
   - *Neatness & Presentation* (10%)
3. **Strongest Area & Primary Focus Area**: Dynamically highlights what the student did best and where they should focus.
4. **Simple, Supportive Language**: Free of confusing academic jargon, ensuring feedback is actionable and encouraging.

---

## 💻 7. Tech Stack

- **Backend**: Python 3.10+, Flask 3.0, Werkzeug 3.0, Jinja2
- **Database**: SQLite 3 with SQLAlchemy ORM
- **Machine Learning & NLP**:
  - `sentence-transformers` (`all-MiniLM-L6-v2`)
  - `scikit-learn` (Random Forest Regressor, TF-IDF Vectorizer)
  - `numpy`, `pandas`, `joblib`
- **Document & Image Processing**:
  - `PyMuPDF` (`fitz`), `pypdf`, `reportlab`
  - `Pillow` (PIL), `OpenCV` (`cv2`)
  - `pytesseract` (Tesseract OCR), `easyocr`

---

## 🚀 8. Running Instructions

### Step 1: Navigate to the Project Directory
```powershell
cd "D:\AI Powered Automated Answer Sheet Evaluation System final 1"
```

### Step 2: Install Required Dependencies (If needed)
```powershell
pip install -r requirements.txt
```

### Step 3: Start the Application Server
```powershell
python run.py
```

The application will start on:
```
http://127.0.0.1:5000
```

---

## 📁 9. Project Directory Structure

```
AI Powered Automated Answer Sheet Evaluation System final 1/
├── app/
│   ├── __init__.py                 # Flask application factory & blueprint registration
│   ├── database/
│   │   ├── __init__.py             # SQLAlchemy database instance
│   │   ├── models.py               # Database schemas (User, Subject, StudentScript, Evaluation, etc.)
│   │   ├── seed.py                 # Initial database seeding for faculty, subjects & allocations
│   │   └── seed_full_curriculum.py # Complete 7-subject curriculum seeder
│   ├── evaluator/
│   │   ├── __init__.py             # Evaluation module interface
│   │   ├── feature_extractor.py    # 8-D multi-signal feature extraction
│   │   ├── model_runner.py         # Dual-mode scoring (Random Forest ML + Rubric) & individual feedback
│   │   ├── ocr_extractor.py        # Hybrid OCR & document image preprocessing
│   │   ├── pipeline.py             # End-to-end evaluation pipeline coordinator
│   │   └── rubric_evaluator.py     # Deterministic 5-criteria analytical college rubric engine
│   ├── routes/
│   │   ├── admin_routes.py         # Administrator console, faculty management & ZIP batch upload
│   │   ├── auth_routes.py          # Unified authentication, session & security verification
│   │   ├── student_routes.py       # Student scorecard lookup, CAPTCHA & PDF scorecard download
│   │   └── teacher_routes.py       # Teacher evaluation dashboard & batch grading coordinator
│   └── templates/
│       ├── admin/                  # Admin dashboard, faculty roster & allocations views
│       ├── auth/                   # Administrator console login
│       ├── student/                # Student lookup & official scorecard result views
│       ├── teacher/                # Dedicated teacher portal & evaluation views
│       ├── about.html              # System architecture & technology details
│       ├── base.html               # Master layout, navbar, theme switcher & footer
│       ├── home.html               # Interactive homepage & real-time visualizer
│       ├── login.html              # Unified login router
│       └── support.html            # Help & documentation guide
├── data/
│   ├── app.db                      # Local SQLite database
│   ├── dataset_7_subjects/         # 7 Engineering subjects curriculum data
│   └── uploads/                    # Temporary storage for uploaded student scripts & question papers
├── models/
│   ├── random_forest/
│   │   └── rf_evaluator.joblib     # Calibrated Random Forest regression model (R² = 0.9756)
│   └── sbert/                      # Local Sentence-BERT all-MiniLM-L6-v2 transformer model weights
├── scripts/
│   ├── generate_subject_datasets.py # Reproducible dataset generator for 7 curriculum subjects
│   ├── generate_complete_viva_guide_pdf.py # Complete viva reference guide generator
│   └── generate_implementation_pdf.py      # Implementation documentation generator
├── static/
│   ├── css/
│   │   └── style.css               # Clean academic design system (Light & Dark theme)
│   └── js/                         # Frontend client interactions
├── README.md                       # Comprehensive project documentation
├── requirements.txt                # Python project dependencies
├── run.py                          # Application startup entry point
└── train_model.py                  # Random Forest ML model training script
```

---

## 📜 10. Academic Project Credits
Developed as an Advanced Academic Final Year Project: **AI Powered Automated Answer Sheet Evaluation System**.  
Engineered for secure, fair, transparent, and scalable university examination assessment.
