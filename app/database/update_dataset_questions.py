import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import re
from app import create_app
from app.database import db
from app.database.models import QuestionPaper, ModelAnswer, Subject
from app.database.seed import create_pdf

def update_all_datasets():
    app = create_app()
    with app.app_context():
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        qp_dir = os.path.join(base_dir, 'data', 'uploads', 'question_papers')
        ma_dir = os.path.join(base_dir, 'data', 'uploads', 'model_answers')
        os.makedirs(qp_dir, exist_ok=True)
        os.makedirs(ma_dir, exist_ok=True)

        dataset = [
            {
                'code': 'CS601',
                'name': 'Machine Learning',
                'qp_file': 'CS601_ML_Midterm_QP.pdf',
                'ma_file': 'CS601_ML_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Differentiate between Supervised and Unsupervised Learning with suitable real-world applications. Explain the role of labeled datasets.'),
                    ('2', '15', 'Elaborate on the Bias-Variance Tradeoff in machine learning models. How do underfitting and overfitting relate to model complexity?'),
                    ('3', '20', 'Explain Gradient Descent optimization algorithm. Formulate the weight update rule and discuss the significance of the learning rate and regularization techniques.')
                ],
                'answers': [
                    ('1', '15', 'Supervised Learning trains algorithms using labeled datasets where inputs map directly to known ground-truth targets (e.g., linear regression, support vector machines, random forests for classification and regression tasks).\n\nUnsupervised Learning discovers hidden intrinsic patterns, underlying cluster geometry, and latent structures from unlabeled data without target labels (e.g., K-Means clustering, Principal Component Analysis dimensionality reduction).'),
                    ('2', '15', 'Bias-Variance Tradeoff represents the fundamental tension in statistical learning.\n\n• Bias: Error resulting from overly simplistic assumptions in the learning algorithm, leading to underfitting where the model fails to capture essential patterns.\n• Variance: Error stemming from hypersensitivity to small fluctuations and noise in the training set, leading to overfitting where the model memorizes training noise and fails to generalize to unseen test data.\n• Total Error: Decomposed into Bias Squared + Variance + Irreducible Error. Optimal model complexity strikes a balanced sweet spot minimizing generalization error.'),
                    ('3', '20', 'Gradient Descent is an iterative first-order optimization algorithm utilized to minimize a convex differentiable loss function J(theta).\n\n• Weight Update Rule: theta := theta - alpha * grad(J(theta)), where alpha represents the learning rate hyperparameter.\n• Learning Rate: An excessively high learning rate causes divergence or oscillation, whereas too small a rate leads to sluggish convergence.\n• Regularization: Overfitting is countered by L1 (Lasso) and L2 (Ridge) penalties, dropout in neural architectures, early stopping on validation loss, and robust cross-validation.')
                ],
                'keywords': 'Supervised learning, Unsupervised learning, Labeled dataset, Classification, Regression, Clustering, PCA, Bias-Variance tradeoff, Underfitting, Overfitting, Model complexity, Generalization error, Gradient descent, Negative gradient, Learning rate alpha, Loss function, Regularization L1 L2, Cross-validation.'
            },
            {
                'code': 'CS602',
                'name': 'DBMS',
                'qp_file': 'CS602_DBMS_Midterm_QP.pdf',
                'ma_file': 'CS602_DBMS_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Explain the ACID properties of a Database Management System with examples illustrating rollback and recovery.'),
                    ('2', '20', 'Explain Normalization from 1NF to BCNF with functional dependencies and anomaly prevention.'),
                    ('3', '15', 'Explain B+ Tree indexing and how it enhances range search performance over hash indexes.')
                ],
                'answers': [
                    ('1', '15', 'ACID Properties ensure transaction reliability in database systems:\n\n• Atomicity: Guarantees all-or-nothing execution where aborted transactions are rolled back completely via write-ahead logging (WAL).\n• Consistency: Preserves relational constraints, cascades, and database invariants before and after transaction execution.\n• Isolation: Prevents concurrent transaction interference using two-phase locking (2PL) or multi-version concurrency control (MVCC).\n• Durability: Ensures committed transactions survive system crashes and power failures by flushing logs to persistent non-volatile disk storage.'),
                    ('2', '20', 'Relational Normalization systematically eliminates redundant data and prevents update/delete anomalies:\n\n• 1NF: Requires atomic attribute domains without repeating groups or multi-valued fields.\n• 2NF: Meets 1NF and removes partial functional dependencies on candidate keys.\n• 3NF: Meets 2NF and eliminates transitive functional dependencies between non-prime attributes.\n• BCNF: Strictly requires that in every non-trivial functional dependency X -> Y, the determinant X must be a superkey.'),
                    ('3', '15', 'B+ Tree Indexing is a self-balancing search tree hierarchy:\n\n• Internal Nodes: Act strictly as search routers directing queries downwards.\n• Leaf Nodes: Store actual record pointers and are doubly linked sequentially.\n• Complexity: Delivers O(log N) point search while enabling high-throughput contiguous range scans, significantly outperforming hash indexes which do not support range searches.')
                ],
                'keywords': 'ACID properties, Atomicity, Consistency, Isolation, Durability, Normalization, 1NF, 2NF, 3NF, BCNF, Functional dependency, B+ Tree indexing, Range queries, Leaf node linking'
            },
            {
                'code': 'CS603',
                'name': 'Operating Systems',
                'qp_file': 'CS603_OS_Midterm_QP.pdf',
                'ma_file': 'CS603_OS_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Explain Process Scheduling algorithms: Round Robin, Shortest Job First (SJF), and Priority Scheduling with turnaround and waiting time metrics.'),
                    ('2', '20', 'Explain Virtual Memory, Paging, Page Fault handling, and the Demand Paging mechanism.'),
                    ('3', '15', "Define Deadlock, state the four Coffman conditions, and explain Deadlock Avoidance using Banker's Algorithm.")
                ],
                'answers': [
                    ('1', '15', 'CPU Process Scheduling coordinates process execution order:\n\n• Shortest Job First (SJF): Schedules shortest CPU burst first. Theoretically minimizes average waiting time but requires burst prediction and risks starvation of long jobs.\n• Round Robin (RR): Preemptive scheduler allocating a fixed time quantum (e.g. 10-20ms) cyclically, ensuring interactive fairness and preventing starvation.\n• Priority Scheduling: Allocates CPU by priority level; uses aging (gradually raising waiting process priority) to prevent starvation.'),
                    ('2', '20', 'Virtual Memory decouples logical address space from physical RAM:\n\n• Paging: Maps fixed-size virtual pages to physical page frames via a page table.\n• Demand Paging: Loads pages into RAM only upon active reference.\n• Page Fault Handling: When a referenced page has valid bit = 0, a hardware trap triggers OS interrupt, the missing block is loaded from swap disk into a free frame, the page table is updated, and the instruction restarts seamlessly.'),
                    ('3', '15', "Deadlock is a condition where a set of processes are blocked because each holds resources while waiting for resources held by others.\n\n• 4 Coffman Conditions: Mutual Exclusion, Hold and Wait, No Preemption, Circular Wait.\n• Banker's Algorithm: Evaluates allocation requests against Available, Max, Allocation, and Need matrices, granting resources only if the resulting system state remains safe.")
                ],
                'keywords': "Process scheduling, Round Robin, SJF, Priority scheduling, Virtual memory, Paging, Demand paging, Page fault, Deadlock, Coffman conditions, Banker's algorithm, Safe state"
            },
            {
                'code': 'CS604',
                'name': 'Computer Networks',
                'qp_file': 'CS604_CN_Midterm_QP.pdf',
                'ma_file': 'CS604_CN_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Compare the OSI 7-Layer Reference Model and TCP/IP 4-Layer Architecture. Detail the role of Transport layer protocols: TCP vs UDP.'),
                    ('2', '20', 'Explain IPv4 addressing, Subnetting, CIDR notation, and the working of Distance Vector Routing vs Link State Routing.'),
                    ('3', '15', 'Explain Congestion Control mechanisms in TCP including Slow Start, Congestion Avoidance, Fast Retransmit, and Fast Recovery.')
                ],
                'answers': [
                    ('1', '15', 'Network Architecture Models:\n\n• OSI 7-Layer Model: Theoretical model (Physical, Data Link, Network, Transport, Session, Presentation, Application).\n• TCP/IP 4-Layer Model: Practical internet model (Network Access, Internet, Transport, Application).\n• TCP vs UDP: TCP is connection-oriented, reliable, with 3-way handshake, sequence numbers, and flow control. UDP is connectionless, lightweight, low-latency, best suited for real-time video/gaming.'),
                    ('2', '20', "IP Addressing and Routing Protocols:\n\n• Subnetting & CIDR: Classless Inter-Domain Routing (/24, /28) mitigates address exhaustion and allows hierarchical route aggregation.\n• Distance Vector Routing (RIP): Nodes exchange Bellman-Ford distance vectors with immediate neighbors, susceptible to count-to-infinity.\n• Link State Routing (OSPF): Nodes flood link-state packets across entire autonomous systems and run Dijkstra's shortest path algorithm for loop-free routing."),
                    ('3', '15', 'TCP Congestion Control Algorithms:\n\n• Slow Start: Exponentially doubles congestion window (cwnd) every RTT until reaching slow start threshold (ssthresh).\n• Congestion Avoidance: Increases cwnd linearly (additive increase) to probe available network capacity.\n• Fast Retransmit: Detects packet loss on receiving 3 duplicate ACKs before timeout.\n• Fast Recovery: Reduces ssthresh to half cwnd and performs multiplicative decrease without resetting to 1 MSS.')
                ],
                'keywords': 'OSI model, TCP/IP, TCP 3-way handshake, UDP, Subnetting, CIDR, Distance Vector, Link State, OSPF, Dijkstra, Congestion control, Slow Start, Congestion Avoidance, Fast Retransmit'
            },
            {
                'code': 'CS605',
                'name': 'Software Engineering',
                'qp_file': 'CS605_SE_Midterm_QP.pdf',
                'ma_file': 'CS605_SE_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Compare Agile Scrum and Traditional Waterfall software development models across requirement volatility, client involvement, and delivery lifecycle.'),
                    ('2', '20', 'Explain Software Testing strategies: Unit Testing, Integration Testing, System Testing, and Acceptance Testing. Contrast White-Box and Black-Box testing.'),
                    ('3', '15', 'Explain Software Design Patterns: Singleton, Factory, and Observer patterns with real-world architectural use cases.')
                ],
                'answers': [
                    ('1', '15', 'Software Development Lifecycles:\n\n• Waterfall Model: Linear, sequential, and disciplined. Requirements are frozen upfront; rigid phase gates make late changes costly.\n• Agile Scrum: Iterative and incremental. Deploys working software in 2-4 week sprints, embracing changing requirements through sprint backlogs, daily standups, and continuous stakeholder feedback.'),
                    ('2', '20', 'Software Verification & Testing Strategies:\n\n• Testing Levels: Unit Testing (isolated modules), Integration Testing (inter-module interfaces), System Testing (end-to-end functionality), Acceptance Testing (UAT client sign-off).\n• White-Box Testing: Evaluates internal code logic, statement coverage, and branch condition paths.\n• Black-Box Testing: Evaluates specification compliance through equivalence partitioning and boundary value analysis without internal code inspection.'),
                    ('3', '15', 'Architectural Design Patterns:\n\n• Singleton Pattern: Ensures a class has only one instance with a global access point (e.g. database connection pools).\n• Factory Pattern: Defines an interface for creating objects, delegating instantiation logic to subclasses.\n• Observer Pattern: Implements a one-to-many publish-subscribe dependency where state changes automatically notify all subscribers (e.g. event-driven UI listeners).')
                ],
                'keywords': 'Agile Scrum, Waterfall, Sprint backlog, Unit testing, Integration testing, White-box, Black-box, Boundary value, Singleton, Factory pattern, Observer pattern, Software architecture'
            },
            {
                'code': 'CS606',
                'name': 'Artificial Intelligence',
                'qp_file': 'CS606_AI_Midterm_QP.pdf',
                'ma_file': 'CS606_AI_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Explain State Space Search representations and compare Uninformed Search (BFS, DFS) vs Informed Search (A*, Greedy Best-First Search).'),
                    ('2', '20', 'Explain Adversarial Search, the Minimax Algorithm, and Alpha-Beta Pruning with pruning condition formulations.'),
                    ('3', '15', 'Explain Knowledge Representation using First-Order Logic (FOL), Unification, and Resolution Refutation.')
                ],
                'answers': [
                    ('1', '15', 'State Space Search Formulation:\n\n• State Space: Formulated via initial state, actions, transition model, goal test, and path cost.\n• Uninformed Search: BFS is complete and optimal for uniform step costs with O(b^d) memory. DFS explores deep paths with O(bm) linear space but is not complete.\n• Informed Search: A* uses f(n) = g(n) + h(n). Admissible heuristics (h(n) <= true cost) guarantee mathematical optimality.'),
                    ('2', '20', 'Adversarial Game Search:\n\n• Minimax: Evaluates zero-sum game trees by alternating between MAX (maximizing utility) and MIN (minimizing utility) through recursive post-order traversal.\n• Alpha-Beta Pruning: Maintains alpha (highest utility found so far for MAX) and beta (lowest utility found so far for MIN). Prunes remaining branches when alpha >= beta without altering optimal minimax value.'),
                    ('3', '15', 'Logic & Automated Reasoning:\n\n• First-Order Logic (FOL): Expresses predicates, functions, objects, quantifiers (universal and existential).\n• Unification: Algorithm finding most general unifier (MGU) substitutions aligning clauses.\n• Resolution Refutation: Negates the target conjecture, converts KB to Conjunctive Normal Form (CNF), and applies resolution inference until producing empty clause nil (proof by contradiction).')
                ],
                'keywords': 'State space search, BFS, DFS, A* algorithm, Heuristic admissibility, Minimax, Alpha-beta pruning, First-order logic, Unification, Resolution refutation, CNF, Automated reasoning'
            },
            {
                'code': 'CS607',
                'name': 'Cyber Security',
                'qp_file': 'CS607_CS_Midterm_QP.pdf',
                'ma_file': 'CS607_CS_Model_Answer.pdf',
                'questions': [
                    ('1', '15', 'Differentiate between Symmetric (AES) and Asymmetric (RSA) Cryptography. Explain how Diffie-Hellman Key Exchange functions.'),
                    ('2', '20', 'Explain Common Cyber Attacks: SQL Injection, Cross-Site Scripting (XSS), Buffer Overflow, and Man-in-the-Middle (MitM) along with mitigation strategies.'),
                    ('3', '15', 'Explain the CIA Triad, Role-Based Access Control (RBAC), and Intrusion Detection Systems (Signature-based vs Anomaly-based IDS).')
                ],
                'answers': [
                    ('1', '15', 'Cryptographic Foundations:\n\n• Symmetric (AES): Uses a single secret shared key for encryption and decryption. Fast for bulk traffic but requires secure key distribution.\n• Asymmetric (RSA/ECC): Uses mathematically paired public and private keys based on prime factorization or discrete logarithms.\n• Diffie-Hellman: Allows two parties over insecure channels to compute a shared secret key via modular exponentiation: K = (g^a)^b mod p without transmitting private exponents a or b.'),
                    ('2', '20', 'Web & System Vulnerabilities:\n\n• SQL Injection (SQLi): Malicious SQL fragments injected into form inputs; mitigated via parameterized queries and prepared statements.\n• Cross-Site Scripting (XSS): Injects executable JavaScript into browser DOM; mitigated by context-aware HTML output encoding and strict CSP headers.\n• Buffer Overflow: Writing beyond allocated memory boundaries; mitigated by bounds checking, non-executable stack (NX/DEP), and ASLR.\n• Man-in-the-Middle (MitM): Intercepts traffic; mitigated using mutual TLS/HTTPS with certificate pinning.'),
                    ('3', '15', 'Security Architecture & Governance:\n\n• CIA Triad: Confidentiality (encryption/RBAC), Integrity (hashing/HMAC/digital signatures), Availability (DDoS mitigation, redundancy).\n• RBAC: Grants permissions strictly based on organizational roles following principle of least privilege.\n• IDS Mechanisms: Signature-based matches known vulnerability signatures (fast, low false-positives). Anomaly-based detects baseline statistical deviations (identifies zero-day exploits).')
                ],
                'keywords': 'Symmetric AES, Asymmetric RSA, Diffie-Hellman, SQL Injection, XSS, Buffer overflow, MitM, CIA triad, RBAC, Signature IDS, Anomaly IDS, Zero-day exploit, Cryptography'
            }
        ]

        for item in dataset:
            subj = Subject.query.filter_by(code=item['code']).first()
            if not subj:
                continue

            # 1. Format QP
            qp_paragraphs = []
            qp_text_parts = []
            for q_num, marks, q_text in item['questions']:
                header = f"### Question {q_num} ({marks} Marks)"
                qp_paragraphs.append(header)
                qp_paragraphs.append(q_text)
                qp_text_parts.append(f"{header}\n{q_text}")

            qp_pdf_path = os.path.join(qp_dir, item['qp_file'])
            create_pdf(
                qp_pdf_path,
                "Department of Computer Science & Engineering",
                f"Course: {item['code']} {item['name']} | Max Marks: 50 | Time: 2 Hours",
                qp_paragraphs
            )

            qp_obj = QuestionPaper.query.filter_by(subject_id=subj.id).first()
            if qp_obj:
                qp_obj.extracted_text = "\n\n".join(qp_text_parts)
                qp_obj.file_path = qp_pdf_path
                qp_obj.file_name = item['qp_file']

            # 2. Format MA (Question-Wise!)
            ma_paragraphs = []
            ma_text_parts = []
            for q_num, marks, ans_text in item['answers']:
                header = f"### Question {q_num} Model Answer ({marks} Marks)"
                ma_paragraphs.append(header)
                ma_paragraphs.append(ans_text)
                ma_text_parts.append(f"{header}\n{ans_text}")

            ma_paragraphs.append("### Core Evaluation Keywords")
            ma_paragraphs.append(item['keywords'])

            ma_pdf_path = os.path.join(ma_dir, item['ma_file'])
            create_pdf(
                ma_pdf_path,
                "Model Answer & Benchmark Evaluation Rubric",
                f"Course: {item['code']} {item['name']} | Department of CSE",
                ma_paragraphs
            )

            ma_obj = ModelAnswer.query.filter_by(subject_id=subj.id).first()
            if ma_obj:
                ma_obj.extracted_text = "\n\n".join(ma_text_parts)
                ma_obj.key_concepts = item['keywords']
                ma_obj.file_path = ma_pdf_path
                ma_obj.file_name = item['ma_file']

        db.session.commit()
        print("SUCCESS: All 7 subjects successfully updated with explicit Question Numbers and Question-Wise Model Answers!")

if __name__ == '__main__':
    update_all_datasets()
