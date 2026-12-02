import os
from app.database import db
from app.database.models import User, Subject, TeacherSubject, StudentScript, QuestionPaper, ModelAnswer
from app.database.seed import create_pdf

def seed_all_subjects_and_scripts(app):
    """
    Seeds comprehensive Question Papers, Model Answers, and 6 diverse student scripts
    for each of the 7 Descriptive Subjects (42 Student Scripts total).
    """
    with app.app_context():
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        qp_dir = os.path.join(base_dir, 'data', 'uploads', 'question_papers')
        ma_dir = os.path.join(base_dir, 'data', 'uploads', 'model_answers')
        ss_dir = os.path.join(base_dir, 'data', 'uploads', 'student_scripts')
        os.makedirs(qp_dir, exist_ok=True)
        os.makedirs(ma_dir, exist_ok=True)
        os.makedirs(ss_dir, exist_ok=True)

        admin = User.query.filter_by(username='admin').first()

        # Curriculum definition across all 7 subjects
        curriculum = [
            # 1. Machine Learning
            {
                "code": "CS601",
                "name": "Machine Learning",
                "qp_title": "CS601 Machine Learning Midterm Question Paper",
                "qp_filename": "CS601_ML_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Differentiate between Supervised and Unsupervised Learning with suitable real-world applications. Explain the role of labeled datasets.",
                    "### Question 2 (15 Marks)",
                    "Elaborate on the Bias-Variance Tradeoff in machine learning models. How do underfitting and overfitting relate to model complexity?",
                    "### Question 3 (20 Marks)",
                    "Explain Gradient Descent optimization algorithm. Formulate the weight update rule and discuss the significance of the learning rate and regularization techniques."
                ],
                "ma_title": "CS601 Machine Learning Standard Model Answer",
                "ma_filename": "CS601_ML_Model_Answer.pdf",
                "ma_text": (
                    "1. Supervised Learning trains algorithms using labeled datasets where inputs map directly to known ground-truth targets (e.g. classification, regression, SVM, Random Forest). Unsupervised Learning discovers hidden intrinsic patterns from unlabeled data without target labels (e.g. K-Means clustering, PCA).\n\n"
                    "2. Bias-Variance Tradeoff: Bias error comes from overly simplistic assumptions (underfitting). Variance error comes from sensitivity to training noise (overfitting). Total Error = Bias^2 + Variance + Irreducible Error. Optimal model complexity strikes an equilibrium minimizing test generalization error.\n\n"
                    "3. Gradient Descent is an iterative optimization method updating weights in negative gradient direction: theta := theta - alpha * grad(J(theta)). Alpha is learning rate. Overfitting is mitigated via L1/L2 regularization, dropout, and cross-validation."
                ),
                "key_concepts": "Supervised learning, Unsupervised learning, Labeled dataset, Bias-Variance tradeoff, Underfitting, Overfitting, Gradient descent, Learning rate, Regularization",
                "students": [
                    ("1BB21CS001", "Aditya Sharma", "excellent", [
                        "### Supervised vs Unsupervised Learning\nSupervised learning utilizes labeled training pairs (X, Y) to optimize a mapping hypothesis, such as Support Vector Machines, Random Forests, and Linear Regression. Unsupervised learning analyzes unlabelled distributions to identify clusters and latent representations via K-Means and PCA.",
                        "### Bias-Variance Tradeoff\nHigh bias stems from oversimplified assumptions leading to underfitting. High variance arises from excessive model complexity memorizing stochastic training noise, leading to overfitting. Total error equals Bias squared plus Variance plus Irreducible error. Optimal complexity minimizes generalization risk.",
                        "### Gradient Descent & Regularization\nGradient Descent iteratively updates parameters along the negative gradient vector: theta := theta - alpha * grad(J(theta)). The learning rate alpha calibrates step size. L1 and L2 weight penalties prevent overfitting."
                    ]),
                    ("1BB21CS002", "Bhavana Rao", "good", [
                        "### Supervised vs Unsupervised\nSupervised learning uses labeled datasets to predict classes or continuous values like regression and classification. Unsupervised learning has no labels and finds patterns like clustering with K-Means.",
                        "### Bias and Variance\nBias is underfitting when models are too simple. Variance is overfitting when models are too complex. The tradeoff finds a balance that minimizes test error.",
                        "### Optimization and Regularization\nGradient descent updates weights using learning rate alpha and derivative of loss function. L2 regularization keeps weights small to stop overfitting."
                    ]),
                    ("1BB21CS003", "Chirag Patel", "average", [
                        "### Machine Learning Types\nSupervised learning uses labels and targets. Unsupervised learning does clustering on data without targets like k-means.",
                        "### Bias and Variance\nBias causes underfitting and variance causes overfitting. Balancing them gives good accuracy.",
                        "### Gradient Descent\nGradient descent reduces error by changing weights in iterations using learning rate. Regularization prevents overfitting."
                    ]),
                    ("1BB21CS004", "Divya Nair", "poor", [
                        "### Supervised and Unsupervised\nSupervised is with teacher and unsupervised is without teacher.",
                        "### Errors\nBias and variance are two types of model errors.",
                        "### Optimization\nGradient descent is used for model training with learning rate."
                    ]),
                    ("1BB21CS005", "Gaurav Joshi", "good", [
                        "### Supervised and Unsupervised Learning\nSupervised algorithms are trained on inputs with ground truth labels for regression and classification. Unsupervised algorithms detect natural clusters in unlabeled data like K-Means and dimensionality reduction via PCA.",
                        "### Model Generalization\nUnderfitting results from high bias where patterns are missed. Overfitting results from high variance where training noise is memorized. We balance both for minimal validation loss.",
                        "### Weight Optimization\nParameters update iteratively: theta = theta - alpha * dJ/dtheta. Learning rate alpha controls convergence speed. Regularization prevents excessive parameter weights."
                    ]),
                    ("1BB21CS006", "Hema Malini", "average", [
                        "### Machine Learning Basics\nSupervised learning uses labelled data. Unsupervised learning has no labels and groups data into clusters.",
                        "### Bias Variance\nBias means simple model. Variance means complex model. We have to balance them.",
                        "### Gradient Descent\nGradient descent minimizes loss using learning rate. Regularization stops overfitting."
                    ])
                ]
            },

            # 2. DBMS
            {
                "code": "CS602",
                "name": "DBMS",
                "qp_title": "CS602 DBMS Midterm Question Paper",
                "qp_filename": "CS602_DBMS_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Explain the ACID properties of a Database Management System with examples illustrating rollback and recovery.",
                    "### Question 2 (20 Marks)",
                    "Explain Normalization from 1NF to BCNF with functional dependencies and anomaly prevention.",
                    "### Question 3 (15 Marks)",
                    "Explain B+ Tree indexing and how it enhances range search performance over hash indexes."
                ],
                "ma_title": "CS602 DBMS Standard Model Answer",
                "ma_filename": "CS602_DBMS_Model_Answer.pdf",
                "ma_text": (
                    "1. ACID Properties ensure transaction reliability: Atomicity (all or nothing execution via WAL rollback), Consistency (preserves database integrity and constraints), Isolation (concurrency control via 2PL or MVCC), and Durability (committed changes persist permanently).\n\n"
                    "2. Normalization eliminates data redundancy and anomalies: 1NF requires atomic values. 2NF removes partial dependency on candidate keys. 3NF removes transitive dependencies. BCNF strictly requires that every determinant X in X -> Y must be a superkey.\n\n"
                    "3. B+ Tree Indexing is a self-balancing search tree where leaf nodes store data pointers connected as a linked list, enabling O(log N) searches and efficient sequential range queries."
                ),
                "key_concepts": "ACID properties, Atomicity, Consistency, Isolation, Durability, Normalization, 1NF, 2NF, 3NF, BCNF, B+ Tree indexing, Range query",
                "students": [
                    ("1BB21CS007", "Eshan Gupta", "excellent", [
                        "### ACID Properties\nAtomicity guarantees all operations succeed or transaction rolls back completely via write-ahead logging (WAL). Consistency preserves relational constraints and invariants. Isolation prevents concurrent transaction interference using two-phase locking (2PL). Durability ensures committed transactions survive power failures.",
                        "### Relational Normalization\n1NF requires atomic attribute domains without repeating groups. 2NF removes partial functional dependencies on candidate keys. 3NF removes transitive dependencies between non-prime attributes. BCNF requires that in every non-trivial functional dependency X -> Y, X must be a superkey.",
                        "### B+ Tree Indexing\nB+ trees maintain balanced multi-level node hierarchies where records exist strictly in doubly linked leaf nodes. This delivers O(log N) point queries and high performance sequential range scans across disk blocks."
                    ]),
                    ("1BB21CS008", "Farhan Ali", "good", [
                        "### ACID Transactions\nACID stands for Atomicity, Consistency, Isolation, and Durability. Atomicity ensures all or nothing execution with rollback. Consistency maintains database validity. Isolation controls concurrent transactions. Durability preserves committed data permanently.",
                        "### Database Normalization\nNormalization eliminates redundancy and anomalies. 1NF has atomic columns. 2NF removes partial dependencies. 3NF removes transitive dependencies. BCNF requires determinant X to be a superkey.",
                        "### Indexing Mechanisms\nB+ trees store values in leaf nodes linked sequentially, making range queries and point queries very fast compared to hash indexes."
                    ]),
                    ("1BB21CS009", "Gayatri Iyer", "good", [
                        "### ACID Concepts\nAtomicity rollback protects uncommitted work. Consistency keeps integrity rules. Isolation uses locks to prevent dirty reads. Durability writes logs to disk so data is not lost.",
                        "### Normal Forms\n1NF avoids arrays and repeating values. 2NF has full functional dependency on primary key. 3NF eliminates transitive dependencies. BCNF is stricter where left hand side of FD is always superkey.",
                        "### B+ Tree Structure\nB+ tree keeps internal nodes for routing and leaf nodes for data records. Linked leaves allow fast range scans."
                    ]),
                    ("1BB21CS010", "Harish Kumar", "average", [
                        "### ACID\nAtomicity is all or nothing. Consistency is keeping DB correct. Isolation is separate transactions. Durability is permanent save.",
                        "### Normalization\n1NF, 2NF, 3NF, BCNF remove data repetition and deletion anomalies in database tables.",
                        "### B+ Tree\nB+ tree is a balanced tree used for fast searching and range queries in DBMS."
                    ]),
                    ("1BB21CS011", "Ishaan Roy", "average", [
                        "### Transaction ACID\nACID properties are atomicity, consistency, isolation, and durability used in DBMS transactions.",
                        "### Forms of Normalization\nNormalization divides tables to stop redundancy from 1NF to 2NF to 3NF and BCNF.",
                        "### Indexing\nB+ trees are tree index structures for database search."
                    ]),
                    ("1BB21CS012", "Jyoti Deshmukh", "poor", [
                        "### ACID\nACID is used for database safety.",
                        "### Normalization\nNormalization makes tables smaller.",
                        "### Indexing\nIndexing is creating index to search fast."
                    ])
                ]
            },

            # 3. Operating Systems
            {
                "code": "CS603",
                "name": "Operating Systems",
                "qp_title": "CS603 Operating Systems Midterm Question Paper",
                "qp_filename": "CS603_OS_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Explain Process Scheduling algorithms: Round Robin, Shortest Job First (SJF), and Priority Scheduling with turnaround and waiting time metrics.",
                    "### Question 2 (20 Marks)",
                    "Explain Virtual Memory, Paging, Page Fault handling, and the Demand Paging mechanism.",
                    "### Question 3 (15 Marks)",
                    "Define Deadlock, state the four Coffman conditions, and explain Deadlock Avoidance using Banker's Algorithm."
                ],
                "ma_title": "CS603 Operating Systems Standard Model Answer",
                "ma_filename": "CS603_OS_Model_Answer.pdf",
                "ma_text": (
                    "1. Process Scheduling coordinates CPU allocation: FCFS is non-preemptive. SJF minimizes average waiting time but risks starvation. Round Robin allocates fixed time quantum ensuring fairness for interactive systems. Priority Scheduling schedules highest priority tasks.\n\n"
                    "2. Virtual Memory decouples logical address space from physical RAM. Demand Paging loads pages only when referenced. A page fault occurs when a valid page is not in RAM, causing OS interrupt, disk block fetch, page table update, and instruction restart.\n\n"
                    "3. Deadlock occurs when processes hold resources while waiting for others. Coffman conditions: Mutual Exclusion, Hold and Wait, No Preemption, Circular Wait. Banker's Algorithm avoids deadlock by testing safe states before resource allocation."
                ),
                "key_concepts": "Process scheduling, Round Robin, SJF, Turnaround time, Virtual memory, Demand paging, Page fault, Deadlock, Coffman conditions, Banker's algorithm",
                "students": [
                    ("1BB21CS013", "Karthik Swaminathan", "excellent", [
                        "### CPU Scheduling Algorithms\nShortest Job First (SJF) provides theoretically optimal average waiting time but requires burst time prediction. Round Robin utilizes a calibrated time quantum giving interactive responsiveness without starvation. Priority scheduling allocates based on importance with aging to prevent starvation.",
                        "### Virtual Memory & Demand Paging\nVirtual memory maps contiguous virtual addresses to discontinuous physical RAM frames via page tables. When an unmapped page is accessed, the MMU triggers a Page Fault interrupt. The OS locates the page on disk, loads it into a free frame, updates the valid-invalid bit in the page table, and restarts the trapped instruction.",
                        "### Deadlock & Banker's Algorithm\nDeadlock requires Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait. Dijkstra's Banker's algorithm avoids deadlock by evaluating resource requests against Available, Max, and Allocation vectors to ensure the system transitions exclusively into verified Safe States."
                    ]),
                    ("1BB21CS014", "Lavanya Menon", "good", [
                        "### Process Scheduling\nRound Robin gives each process a time quantum, making it fair for multitasking. SJF executes shortest burst time jobs first for low waiting time. Priority scheduling runs highest priority first.",
                        "### Virtual Memory Paging\nDemand paging brings pages from secondary storage into RAM only when needed. A page fault occurs when a page is absent from RAM, triggering an OS handler to load the page from disk and update page tables.",
                        "### Deadlock and Avoidance\nDeadlock happens when processes cannot proceed due to circular resource waiting. The four conditions are mutual exclusion, hold and wait, no preemption, and circular wait. Banker's algorithm prevents unsafe allocations."
                    ]),
                    ("1BB21CS015", "Manish Varma", "good", [
                        "### CPU Scheduling\nRound Robin uses time slices to share CPU fairly. Shortest Job First orders by execution time. Metrics are turnaround time and waiting time.",
                        "### Memory Management\nPaging splits memory into fixed size frames. Virtual memory lets programs larger than RAM execute using page tables and page fault handling.",
                        "### Deadlock Handling\nDeadlock conditions: mutual exclusion, hold & wait, no preemption, circular wait. Banker's algorithm checks safe states before allocating resources."
                    ]),
                    ("1BB21CS016", "Neha Kulkarni", "average", [
                        "### Scheduling\nSJF and Round Robin are algorithms for CPU process execution with waiting time.",
                        "### Virtual Memory\nVirtual memory uses hard drive space as RAM when RAM is full. Page fault loads missing pages.",
                        "### Deadlock\nDeadlock is when processes wait forever for resources. Banker algorithm is used to avoid it."
                    ]),
                    ("1BB21CS017", "Omkar Shinde", "average", [
                        "### CPU Scheduling\nRound Robin runs processes with time slice quantum. SJF runs shortest jobs.",
                        "### Paging\nVirtual memory uses paging to run big programs. Page fault occurs when page is not in RAM.",
                        "### Deadlock Conditions\nDeadlock has mutual exclusion and circular wait conditions."
                    ]),
                    ("1BB21CS018", "Pooja Hegde", "poor", [
                        "### Scheduling\nOS schedules processes using queues.",
                        "### Memory\nVirtual memory is fast memory for OS.",
                        "### Deadlock\nDeadlock stops the computer from working."
                    ])
                ]
            },

            # 4. Computer Networks
            {
                "code": "CS604",
                "name": "Computer Networks",
                "qp_title": "CS604 Computer Networks Midterm Question Paper",
                "qp_filename": "CS604_CN_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Compare the OSI 7-Layer Reference Model and TCP/IP 4-Layer Architecture with protocol encapsulation.",
                    "### Question 2 (20 Marks)",
                    "Explain the TCP Three-Way Handshake, Flow Control using Sliding Window, and Congestion Control (Slow Start, Congestion Avoidance).",
                    "### Question 3 (15 Marks)",
                    "Differentiate between Distance Vector (Bellman-Ford) and Link State (Dijkstra) routing algorithms."
                ],
                "ma_title": "CS604 Computer Networks Standard Model Answer",
                "ma_filename": "CS604_CN_Model_Answer.pdf",
                "ma_text": (
                    "1. OSI vs TCP/IP: OSI has 7 layers (Physical, Data Link, Network, Transport, Session, Presentation, Application). TCP/IP collapses session/presentation into Application and combines bottom layers into Network Interface, using IP at Internet layer and TCP/UDP at Transport.\n\n"
                    "2. TCP Handshake: Client sends SYN, Server sends SYN-ACK, Client sends ACK. Flow control uses sliding window advertise window size (rwnd). Congestion control uses Slow Start (exponential cwnd increase) and Congestion Avoidance (additive increase after ssthresh) with Fast Retransmit.\n\n"
                    "3. Routing: Distance Vector uses Bellman-Ford sharing full routing tables with direct neighbors (suffers from count-to-infinity). Link State uses Dijkstra sharing link state packets globally to compute shortest path tree."
                ),
                "key_concepts": "OSI 7 layer, TCP/IP, Three-way handshake, SYN SYN-ACK ACK, Sliding window, Congestion control, Slow start, Distance vector, Link state, Dijkstra",
                "students": [
                    ("1BB21CS019", "Pranav Anand", "excellent", [
                        "### OSI vs TCP/IP Architectures\nThe OSI model defines 7 distinct abstract layers with formal interfaces, while TCP/IP is a practical 4-layer protocol suite (Network Access, Internet, Transport, Application). Data encapsulation prepends headers at each layer down to physical bit transmission.",
                        "### TCP Connection & Transmission Dynamics\nTCP connection setup uses a Three-Way Handshake: SYN -> SYN-ACK -> ACK. Flow control prevents receiver buffer overrun using sliding window advertised window (rwnd). Congestion control regulates network traffic using cwnd: Slow Start doubles cwnd every RTT until ssthresh, transitioning to Congestion Avoidance with additive increase.",
                        "### Routing Algorithms: Distance Vector vs Link State\nDistance Vector (RIP/Bellman-Ford) periodically exchanges distance vectors only with direct neighbors, creating slow convergence and count-to-infinity risks. Link State (OSPF/Dijkstra) floods local link states globally, enabling each router to construct an identical network topology graph and compute least-cost shortest paths."
                    ]),
                    ("1BB21CS020", "Rashmi Bhat", "good", [
                        "### OSI and TCP/IP\nOSI has 7 layers while TCP/IP has 4 layers combining application, presentation, and session into one. Encapsulation adds headers at each layer.",
                        "### TCP Handshake & Controls\nConnection establishment uses SYN, SYN-ACK, ACK. Flow control uses sliding window so sender does not overflow receiver buffer. Congestion control uses slow start and congestion avoidance.",
                        "### Distance Vector vs Link State\nDistance vector shares routing tables with neighbors using Bellman Ford. Link state floods link status and uses Dijkstra algorithm for shortest path."
                    ]),
                    ("1BB21CS021", "Rohit Sen", "good", [
                        "### Network Layer Models\nOSI is 7 layers and TCP/IP is 4 layers with IP and TCP protocols. Headers are added during transmission.",
                        "### TCP Handshake and Windows\nThree way handshake: SYN packet, SYN-ACK response, and final ACK. Sliding window controls data flow. Slow start increases congestion window exponentially.",
                        "### Routing Protocols\nDistance vector shares hop count with neighbors. Link state broadcasts link information and runs Dijkstra algorithm."
                    ]),
                    ("1BB21CS022", "Sanjana Murthy", "average", [
                        "### OSI Model\nOSI has physical, data link, network, transport, session, presentation, and application layers.",
                        "### TCP\nTCP handshake is SYN, SYN-ACK, ACK. Sliding window manages buffer speed.",
                        "### Routing\nDistance vector uses Bellman Ford and Link state uses Dijkstra shortest path."
                    ]),
                    ("1BB21CS023", "Shankar Das", "average", [
                        "### Network Layers\nOSI model has 7 layers and TCP/IP has 4 layers used in internet communication.",
                        "### TCP Handshake\nThree way handshake connects client and server with SYN and ACK.",
                        "### Routing\nRouting sends packets through shortest paths using algorithms."
                    ]),
                    ("1BB21CS024", "Tanvi Agarwal", "poor", [
                        "### OSI Layers\nComputer networks use layers like application and transport.",
                        "### TCP\nTCP is reliable communication protocol for internet.",
                        "### Routing\nRouters route data between computers."
                    ])
                ]
            },

            # 5. Software Engineering
            {
                "code": "CS605",
                "name": "Software Engineering",
                "qp_title": "CS605 Software Engineering Midterm Question Paper",
                "qp_filename": "CS605_SE_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Compare Agile Scrum and Traditional Waterfall software development lifecycles in terms of requirement flexibility, sprint iterations, and client feedback.",
                    "### Question 2 (20 Marks)",
                    "Explain Creational, Structural, and Behavioral Design Patterns with detailed examples of Singleton, Factory, and Observer patterns.",
                    "### Question 3 (15 Marks)",
                    "Explain Continuous Integration and Continuous Delivery (CI/CD) pipelines, automated unit testing, and test-driven development (TDD)."
                ],
                "ma_title": "CS605 Software Engineering Standard Model Answer",
                "ma_filename": "CS605_SE_Model_Answer.pdf",
                "ma_text": (
                    "1. Agile vs Waterfall: Waterfall is linear, sequential, and rigid where changes are costly after requirement sign-off. Agile Scrum is iterative, adaptive, delivering working software increments in 2-4 week sprints with continuous stakeholder collaboration.\n\n"
                    "2. Design Patterns: Singleton (Creational) guarantees a class has only one instance with global access. Factory Method (Creational) delegates object instantiation to subclasses. Observer (Behavioral) defines a one-to-many dependency where subjects notify observers of state changes.\n\n"
                    "3. CI/CD & Testing: Continuous Integration merges code into shared mainline triggering automated builds and unit tests. Continuous Delivery deploys passing builds to staging/production. TDD follows Red-Green-Refactor cycle."
                ),
                "key_concepts": "Agile Scrum, Waterfall SDLC, Sprints, Design patterns, Singleton, Factory, Observer, CI/CD pipeline, Automated testing, Test-driven development TDD",
                "students": [
                    ("1BB21CS025", "Uday Kiran", "excellent", [
                        "### Agile Scrum vs Waterfall SDLC\nWaterfall follows rigid sequential phases (Requirements -> Design -> Implementation -> Verification -> Maintenance), creating high risk when requirements evolve. Agile Scrum embraces changing requirements through sprint backlogs, daily standups, and bi-weekly releasable increments with rapid user feedback loops.",
                        "### Software Design Patterns\nSingleton ensures single instance lifecycle with synchronized global point of access. Factory Method abstracts object creation decoupling client code from concrete implementations. Observer establishes a publisher-subscriber contract where state mutations in the subject automatically trigger updates in subscribed observers.",
                        "### CI/CD Pipelines and TDD\nCI/CD automates code integration, linting, unit test suites, and zero-downtime deployment pipelines. Test-Driven Development (TDD) executes the Red-Green-Refactor cycle: write failing unit test first, write minimal code to pass, then refactor cleanly."
                    ]),
                    ("1BB21CS026", "Varun Mehta", "good", [
                        "### Agile and Waterfall\nWaterfall is a linear model where each phase must finish before the next. Agile Scrum works in 2-4 week sprints, allowing continuous changes and regular client feedback.",
                        "### Design Patterns\nSingleton pattern ensures only one object instance exists in the application. Factory pattern creates objects without exposing instantiation logic. Observer pattern notifies multiple subscriber objects when data changes.",
                        "### CI/CD Automation\nCI/CD pipelines automatically build code and run tests whenever new commits are pushed. TDD means writing unit tests before writing application code."
                    ]),
                    ("1BB21CS027", "Vidya Sagar", "good", [
                        "### SDLC Methodologies\nWaterfall is structured and rigid. Agile Scrum is flexible and iterative with sprint planning and retrospectives.",
                        "### Key Design Patterns\nSingleton allows single instance access. Factory creates subclasses dynamically. Observer updates dependent observers on events.",
                        "### Automated CI/CD\nContinuous Integration tests code changes continuously. Test Driven Development follows red-green-refactor steps."
                    ]),
                    ("1BB21CS028", "Yashwanth Reddy", "average", [
                        "### Agile Scrum\nAgile uses sprints of 2 weeks to build software iteratively while Waterfall is step by step.",
                        "### Patterns\nSingleton pattern has one instance. Factory pattern creates objects. Observer notifies listeners.",
                        "### CI/CD\nCI/CD pipeline runs automated testing on software builds."
                    ]),
                    ("1BB21CS029", "Zoya Khan", "average", [
                        "### Software Lifecycles\nAgile has daily standup and sprints. Waterfall is older sequential model.",
                        "### Design Patterns\nSingleton makes one class object. Factory makes new instances.",
                        "### Testing\nUnit testing checks code functions for bugs."
                    ]),
                    ("1BB21CS030", "Akash Deep", "poor", [
                        "### Agile\nAgile is fast development for software projects.",
                        "### Patterns\nDesign patterns are templates for code.",
                        "### CI/CD\nCI/CD is used in DevOps."
                    ])
                ]
            },

            # 6. Artificial Intelligence
            {
                "code": "CS606",
                "name": "Artificial Intelligence",
                "qp_title": "CS606 Artificial Intelligence Midterm Question Paper",
                "qp_filename": "CS606_AI_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Explain State Space Search representations and compare Uninformed (BFS, DFS) with Informed Search (A* Algorithm) using admissible heuristics.",
                    "### Question 2 (20 Marks)",
                    "Explain Adversarial Search using the Minimax Algorithm and Alpha-Beta Pruning with pruning condition evaluations.",
                    "### Question 3 (15 Marks)",
                    "Explain Knowledge Representation using First-Order Predicate Logic (FOPL) and Resolution Refutation."
                ],
                "ma_title": "CS606 Artificial Intelligence Standard Model Answer",
                "ma_filename": "CS606_AI_Model_Answer.pdf",
                "ma_text": (
                    "1. Search: State space consists of initial state, actions, transition model, and goal test. BFS is complete and optimal for unit step costs. DFS explores deep paths with O(bm) memory. A* algorithm uses evaluation function f(n) = g(n) + h(n), guaranteed complete and optimal when heuristic h(n) is admissible (never overestimates).\n\n"
                    "2. Adversarial Search: Minimax algorithm recursively computes optimal decisions in two-player zero-sum games (MAX maximizes utility, MIN minimizes). Alpha-Beta pruning eliminates subtrees without altering result when beta <= alpha (alpha = best value for MAX, beta = best value for MIN).\n\n"
                    "3. Knowledge Representation: First-Order Predicate Logic (FOPL) uses objects, relations, and quantifiers (universal, existential). Resolution Refutation converts sentences to CNF and resolves complementary literals to derive contradiction (empty clause)."
                ),
                "key_concepts": "State space search, BFS DFS, A* algorithm, Admissible heuristic, Minimax algorithm, Alpha-Beta pruning, First-Order Logic FOPL, Resolution refutation, CNF",
                "students": [
                    ("1BB21CS031", "Ananya Deshpande", "excellent", [
                        "### Informed and Uninformed Search\nState space search navigates states using initial state, successors, and goal verification. BFS guarantees optimal solutions for uniform step cost but has exponential O(b^d) memory. A* Search uses evaluation function f(n) = g(n) + h(n), where g(n) is path cost from root and h(n) is an admissible heuristic (never overestimating true cost), ensuring complete and optimal search.",
                        "### Adversarial Minimax & Alpha-Beta Pruning\nMinimax computes optimal moves for zero-sum two-player games by evaluating MAX and MIN nodes recursively. Alpha-Beta pruning eliminates branches that cannot influence the final decision by maintaining alpha (MAX's guaranteed minimum) and beta (MIN's guaranteed maximum), pruning when beta <= alpha.",
                        "### First-Order Logic & Resolution\nFOPL models domain semantics using predicates, functions, and quantifiers (forall, exists). Automated theorem proving employs Resolution Refutation: negate goal, convert to Conjunctive Normal Form (CNF), unify complementary literals, and derive empty clause (contradiction)."
                    ]),
                    ("1BB21CS032", "Bharat Chandra", "good", [
                        "### Search Algorithms\nBFS and DFS are blind searches. A* search is an informed heuristic search using f(n) = g(n) + h(n). If heuristic h(n) is admissible, A* finds optimal path.",
                        "### Minimax and Pruning\nMinimax searches game trees where one player tries to maximize score and opponent tries to minimize it. Alpha-beta pruning cuts branches when beta <= alpha, saving computation time.",
                        "### First Order Logic\nFOPL represents knowledge with predicates and quantifiers. Resolution refutation negates hypothesis and derives contradiction to prove theorems."
                    ]),
                    ("1BB21CS033", "Chetan Bhagat", "good", [
                        "### AI Search Methods\nA* search combines path cost g(n) and heuristic estimate h(n). Admissible heuristic guarantees optimal path.",
                        "### Game Playing\nMinimax algorithm explores moves in chess or tic-tac-toe. Alpha beta pruning skips unnecessary nodes.",
                        "### Logic Representation\nKnowledge is represented in First Order Logic using forall and exists. Resolution refutation proves validity."
                    ]),
                    ("1BB21CS034", "Deepak Verma", "average", [
                        "### Search in AI\nBFS searches breadth first and DFS goes deep. A* uses heuristic formula f=g+h.",
                        "### Minimax\nMinimax is used for two player games with alpha beta pruning to cut branches.",
                        "### Logic\nFirst order logic uses predicates to write facts and rules."
                    ]),
                    ("1BB21CS035", "Ekta Kapoor", "average", [
                        "### Search\nA* algorithm is a heuristic search for path finding in state space.",
                        "### Minimax\nMinimax has MAX and MIN players. Alpha beta pruning makes it faster.",
                        "### Knowledge\nLogic expresses knowledge in artificial intelligence."
                    ]),
                    ("1BB21CS036", "Faisal Qureshi", "poor", [
                        "### AI Search\nAI searches for answers in graphs using algorithms.",
                        "### Games\nMinimax is game algorithm in AI.",
                        "### Logic\nLogic is used for reasoning."
                    ])
                ]
            },

            # 7. Cyber Security
            {
                "code": "CS607",
                "name": "Cyber Security",
                "qp_title": "CS607 Cyber Security Midterm Question Paper",
                "qp_filename": "CS607_CS_Midterm_QP.pdf",
                "qp_questions": [
                    "### Question 1 (15 Marks)",
                    "Differentiate between Symmetric (AES) and Asymmetric (RSA) Cryptography, key distribution, and computational complexity.",
                    "### Question 2 (20 Marks)",
                    "Explain Public Key Infrastructure (PKI), Digital Signatures (SHA-256 with RSA/ECDSA), and Certificate Authorities (CAs).",
                    "### Question 3 (15 Marks)",
                    "Explain common web application vulnerabilities: SQL Injection (SQLi), Cross-Site Scripting (XSS), and Man-in-the-Middle (MITM) attacks with countermeasures."
                ],
                "ma_title": "CS607 Cyber Security Standard Model Answer",
                "ma_filename": "CS607_CS_Model_Answer.pdf",
                "ma_text": (
                    "1. Cryptography: Symmetric (AES) uses identical shared key for encryption and decryption, offering high speed for bulk data but requiring secure key exchange (Diffie-Hellman). Asymmetric (RSA/ECC) uses public-private key pairs, solving key distribution but computationally heavier.\n\n"
                    "2. PKI & Digital Signatures: Digital signatures hash message via SHA-256 and encrypt hash with sender's private key, ensuring authenticity, integrity, and non-repudiation. Certificate Authorities (CAs) issue X.509 digital certificates binding identities to public keys.\n\n"
                    "3. Vulnerabilities: SQL Injection manipulates queries via untrusted inputs (mitigated with parameterized queries / prepared statements). XSS injects malicious scripts into browser context (mitigated with HTML sanitization, CSP). MITM intercepts network traffic (mitigated with TLS/HTTPS)."
                ),
                "key_concepts": "Symmetric AES, Asymmetric RSA, Public key infrastructure PKI, Digital signatures, SHA-256, Certificate Authority CA, SQL injection, Prepared statements, XSS, MITM TLS",
                "students": [
                    ("1BB21CS037", "Girish Karnad", "excellent", [
                        "### Symmetric vs Asymmetric Cryptography\nSymmetric cryptography (AES-256) relies on a single shared secret key for encryption and decryption, delivering gigabit-level throughput ideal for bulk payload encryption. Asymmetric cryptography (RSA-4096, ECC) utilizes mathematically linked public and private key pairs, solving key distribution without pre-shared secrets.",
                        "### Public Key Infrastructure & Digital Signatures\nDigital signatures achieve authenticity, data integrity, and non-repudiation by hashing plaintext with SHA-256 and encrypting the digest using the signer's private key; verification uses the public key. Certificate Authorities (CAs) validate entity identities and issue X.509 certificates establishing a hierarchical chain of trust.",
                        "### Web Attack Mitigation\nSQL Injection exploits concatenated dynamic queries (defended using parameterized prepared statements and ORM abstractions). Cross-Site Scripting (XSS) executes arbitrary JavaScript in victim sessions (countered with context-aware output encoding and Content Security Policy). MITM is prevented using mandatory TLS 1.3 encryption with certificate pinning."
                    ]),
                    ("1BB21CS038", "Harshita Gour", "good", [
                        "### Cryptographic Systems\nSymmetric encryption uses one secret key for both encryption and decryption like AES. Asymmetric encryption uses public and private keys like RSA. Symmetric is faster while asymmetric solves key exchange.",
                        "### Digital Signatures and PKI\nA digital signature hashes a message with SHA-256 and encrypts the hash with the sender's private key. CAs issue digital certificates to verify public key ownership.",
                        "### Web Security Threats\nSQL injection allows attackers to run unauthorized SQL commands; it is prevented with prepared statements. XSS injects scripts into web pages; it is prevented with input sanitization. MITM is prevented with HTTPS TLS."
                    ]),
                    ("1BB21CS039", "Irfan Habib", "good", [
                        "### Encryption Types\nAES is symmetric encryption with fast processing. RSA is asymmetric encryption with public and private keys.",
                        "### PKI and Signatures\nDigital signatures provide integrity and authentication using SHA-256 hash. Certificate Authorities sign public certificates.",
                        "### Attacks and Defense\nSQL injection is prevented by using prepared statements. XSS is prevented by escaping HTML. HTTPS protects against Man in the middle attacks."
                    ]),
                    ("1BB21CS040", "Jahnvi Kapoor", "average", [
                        "### Symmetric and Asymmetric\nSymmetric has one key and asymmetric has two keys for encryption and decryption.",
                        "### Digital Signature\nDigital signature signs documents with private key to prove identity and prevent tampering.",
                        "### Web Attacks\nSQL injection attacks database and XSS attacks web browser. We use security filters and SSL."
                    ]),
                    ("1BB21CS041", "Karan Johar", "average", [
                        "### Cryptography\nAES is symmetric cipher and RSA is asymmetric public key cipher.",
                        "### PKI\nPKI manages certificates issued by Certificate Authority.",
                        "### Security\nSQL injection happens on input fields. HTTPS protects network packets."
                    ]),
                    ("1BB21CS042", "Lata Mangeshkar", "poor", [
                        "### Cryptography\nEncryption scrambles secret messages with keys.",
                        "### Signatures\nSignatures are used to sign files digitally.",
                        "### Hacking\nHackers use SQL injection to break databases."
                    ])
                ]
            }
        ]

        # Seed each curriculum item
        total_scripts_added = 0
        for item in curriculum:
            subj = Subject.query.filter_by(name=item["name"]).first()
            if not subj:
                continue

            # 1. Question Paper
            qp_path = os.path.join(qp_dir, item["qp_filename"])
            if not os.path.exists(qp_path):
                create_pdf(
                    qp_path,
                    f"Department of Computer Science & Engineering",
                    f"Course: {item['code']} {item['name']} | Max Marks: 50 | Time: 2 Hours",
                    item["qp_questions"]
                )

            qp_obj = QuestionPaper.query.filter_by(title=item["qp_title"]).first()
            if not qp_obj:
                qp_obj = QuestionPaper(
                    subject_id=subj.id,
                    title=item["qp_title"],
                    file_path=qp_path,
                    file_name=item["qp_filename"],
                    extracted_text=" ".join(item["qp_questions"]),
                    uploaded_by=admin.id if admin else None
                )
                db.session.add(qp_obj)

            # 2. Model Answer
            ma_path = os.path.join(ma_dir, item["ma_filename"])
            if not os.path.exists(ma_path):
                create_pdf(
                    ma_path,
                    "Model Answer & Benchmark Evaluation Rubric",
                    f"Course: {item['code']} {item['name']} | Department of CSE",
                    [
                        "### Canonical Model Answer",
                        item["ma_text"],
                        "### Core Evaluation Keywords",
                        item["key_concepts"]
                    ]
                )

            ma_obj = ModelAnswer.query.filter_by(title=item["ma_title"]).first()
            if not ma_obj:
                ma_obj = ModelAnswer(
                    subject_id=subj.id,
                    title=item["ma_title"],
                    file_path=ma_path,
                    file_name=item["ma_filename"],
                    extracted_text=item["ma_text"],
                    key_concepts=item["key_concepts"],
                    uploaded_by=admin.id if admin else None
                )
                db.session.add(ma_obj)

            # 3. 6 Student Scripts per subject
            for usn, sname, quality, paragraphs in item["students"]:
                filename = f"{usn}_{sname.replace(' ', '_')}_{item['name'].replace(' ', '_')}.pdf"
                pdf_path = os.path.join(ss_dir, filename)

                create_pdf(
                    pdf_path,
                    f"Student Examination Answer Script - {item['name']}",
                    f"USN: {usn} | Name: {sname} | Course: {item['code']}",
                    paragraphs
                )

                extracted_text = " ".join([p.replace("### ", "") for p in paragraphs])

                script_obj = StudentScript.query.filter_by(usn=usn, subject_id=subj.id).first()
                if not script_obj:
                    script_obj = StudentScript(
                        usn=usn,
                        student_name=sname,
                        subject_id=subj.id,
                        file_path=pdf_path,
                        file_name=filename,
                        extracted_text=extracted_text,
                        status='Pending'
                    )
                    db.session.add(script_obj)
                    total_scripts_added += 1
                else:
                    script_obj.file_path = pdf_path
                    script_obj.file_name = filename
                    script_obj.extracted_text = extracted_text

        db.session.commit()
        print(f"Successfully configured Question Papers, Model Answers, and {total_scripts_added} student scripts across ALL 7 descriptive subjects!")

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
    seed_all_subjects_and_scripts(app)
