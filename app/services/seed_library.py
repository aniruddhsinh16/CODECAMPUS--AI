"""Idempotent original question-library and company-guide seeds."""
from app.extensions import db
from app.models.company import Company, CompanyQuestion
from app.models.practice_question import PracticeQuestion


PRACTICE_QUESTIONS = [
    ("dsa-binary-search", "Binary search comparisons", "In the worst case, how many comparisons does binary search need for a sorted array of n distinct values?", "DSA", "Searching", "Easy", {"A": "O(1)", "B": "O(log n)", "C": "O(n)", "D": "O(n log n)"}, "B", "O(log n)", "Each comparison discards about half of the remaining search range, so the number of comparisons grows logarithmically."),
    ("dsa-fifo", "First in, first out", "Which data structure naturally removes items in the same order they were added?", "DSA", "Queues", "Easy", {"A": "Stack", "B": "Queue", "C": "Binary search tree", "D": "Heap"}, "B", "Queue", "A queue inserts at the rear and removes from the front, which gives FIFO order."),
    ("dsa-duplicate", "Detecting duplicates", "For an unsorted array of n integers, which approach detects whether any value repeats in O(n) average time?", "DSA", "Hashing", "Medium", {"A": "Compare every pair", "B": "Sort, then scan adjacent values", "C": "Insert values into a hash set while checking membership", "D": "Run binary search once"}, "C", "Use a hash set", "A hash set offers average constant-time membership checks, so one pass takes O(n) average time and O(n) extra space."),
    ("dsa-unweighted-shortest-path", "Shortest path in an unweighted graph", "Which traversal finds a shortest path by number of edges in an unweighted graph?", "DSA", "Graph traversal", "Medium", {"A": "Depth-first search", "B": "Breadth-first search", "C": "Heap sort", "D": "Binary search"}, "B", "Breadth-first search", "BFS explores vertices in layers of increasing distance, so the first discovery of a vertex uses the fewest edges."),
    ("apt-percent", "Percentage calculation", "What is 15% of 240?", "Aptitude", "Percentages", "Easy", {"A": "24", "B": "30", "C": "36", "D": "40"}, "C", "36", "15% of 240 is 0.15 x 240 = 36."),
    ("apt-ratio", "Divide in a ratio", "A total of 64 is divided in the ratio 3:5. What is the smaller share?", "Aptitude", "Ratios", "Easy", {"A": "18", "B": "24", "C": "32", "D": "40"}, "B", "24", "There are 8 equal parts. Each part is 64/8 = 8, so the smaller share is 3 x 8 = 24."),
    ("apt-average", "Arithmetic mean", "What is the average of 12, 18, and 30?", "Aptitude", "Averages", "Easy", {"A": "18", "B": "20", "C": "22", "D": "24"}, "B", "20", "The sum is 60, and 60 divided by 3 values is 20."),
    ("apt-sequence", "Number sequence", "What number comes next: 2, 6, 12, 20, 30, ...?", "Aptitude", "Number patterns", "Medium", {"A": "36", "B": "40", "C": "42", "D": "44"}, "C", "42", "The differences are 4, 6, 8, and 10. Increasing the difference by 2 gives a next difference of 12, so the next term is 42."),
    ("dbms-primary-key", "Primary key constraint", "Which statement describes a relational table's primary key?", "DBMS", "Keys and constraints", "Easy", {"A": "It may contain duplicate values", "B": "It uniquely identifies each row and cannot be NULL", "C": "It must reference another table", "D": "It can contain only text"}, "B", "It uniquely identifies each row and cannot be NULL", "A primary key enforces uniqueness for rows and does not allow NULL key values."),
    ("dbms-atomicity", "ACID atomicity", "In a database transaction, what does atomicity mean?", "DBMS", "Transactions", "Easy", {"A": "A transaction is all completed or rolled back", "B": "Concurrent transactions never run", "C": "Data is always stored alphabetically", "D": "Every query uses an index"}, "A", "A transaction is all completed or rolled back", "Atomicity makes a transaction an all-or-nothing unit: partial effects are not committed."),
    ("dbms-index", "Database indexes", "What is a common trade-off of adding an index to a frequently updated table?", "DBMS", "Indexes", "Medium", {"A": "Reads and writes both always become faster", "B": "Some reads can become faster, while writes must maintain the index", "C": "The table no longer needs a primary key", "D": "Indexes prevent transactions"}, "B", "Some reads can become faster, while writes must maintain the index", "An index can reduce search work for suitable queries, but inserts, updates, and deletes also need index maintenance."),
    ("os-process-thread", "Processes and threads", "Which statement is generally true for threads in the same process?", "Operating Systems", "Processes and threads", "Easy", {"A": "They share the process address space", "B": "Each has a separate operating system", "C": "They cannot run concurrently", "D": "They never share open resources"}, "A", "They share the process address space", "Threads in one process share its address space and process resources, while each thread has its own execution state such as a stack."),
    ("os-round-robin", "Round-robin scheduling", "Which scheduling method gives each ready process a time slice in turn?", "Operating Systems", "CPU scheduling", "Easy", {"A": "First come, first served", "B": "Round robin", "C": "Non-preemptive shortest job first", "D": "Batch sorting"}, "B", "Round robin", "Round-robin scheduling cycles through the ready queue and lets each process run for a bounded time quantum."),
    ("os-deadlock", "Deadlock conditions", "Which condition means a process is waiting for a resource held by another process in a cycle?", "Operating Systems", "Deadlocks", "Medium", {"A": "Mutual exclusion", "B": "Hold and wait", "C": "Circular wait", "D": "Preemption"}, "C", "Circular wait", "Circular wait means there is a cycle of processes, each waiting for a resource held by the next process."),
    ("net-dns", "DNS purpose", "What is the primary purpose of DNS?", "Computer Networks", "DNS", "Easy", {"A": "Encrypt every application payload", "B": "Resolve domain names to IP addresses", "C": "Assign CPU time slices", "D": "Detect duplicate database rows"}, "B", "Resolve domain names to IP addresses", "DNS lets clients discover address records associated with domain names."),
    ("net-tcp", "TCP properties", "Which description best matches TCP?", "Computer Networks", "Transport protocols", "Easy", {"A": "A connection-oriented, reliable, ordered byte stream", "B": "A connectionless protocol with no delivery guarantees", "C": "A protocol used only for name resolution", "D": "A routing algorithm"}, "A", "A connection-oriented, reliable, ordered byte stream", "TCP establishes a connection and provides reliable, ordered delivery of a byte stream, using retransmission and sequencing."),
    ("net-http-404", "HTTP status 404", "What does an HTTP 404 status normally indicate?", "Computer Networks", "HTTP", "Easy", {"A": "The server successfully created a resource", "B": "The requested resource was not found", "C": "The client must authenticate", "D": "The server is redirecting permanently"}, "B", "The requested resource was not found", "HTTP 404 means the server did not find a current representation for the requested resource."),
    ("oop-encapsulation", "Encapsulation", "Which example best illustrates encapsulation?", "OOP", "Encapsulation", "Easy", {"A": "Hiding internal state behind methods that control access", "B": "Sorting objects by memory address", "C": "Copying every field into global variables", "D": "Calling a method without an object"}, "A", "Hiding internal state behind methods that control access", "Encapsulation groups state with operations and controls how callers access or change that state."),
    ("oop-polymorphism", "Polymorphism", "What does polymorphism allow in object-oriented programming?", "OOP", "Polymorphism", "Easy", {"A": "Different types to respond through a shared interface", "B": "A class to have no methods", "C": "Every object to use identical state", "D": "A program to avoid functions"}, "A", "Different types to respond through a shared interface", "Code can use a common interface while the concrete type supplies its behavior, such as through method overriding."),
    ("oop-override", "Method overriding", "In Java, when a subclass overrides an instance method, which implementation is selected for a virtual call?", "OOP", "Inheritance", "Medium", {"A": "Always the superclass implementation", "B": "The implementation for the object's runtime class", "C": "The first method alphabetically", "D": "Both implementations are always called"}, "B", "The implementation for the object's runtime class", "For an overridable instance method, Java uses dynamic dispatch based on the runtime class of the object."),
]

COMPANIES = [
    ("TCS", "Technology services", "General preparation guide and original practice prompts.", "https://www.tcs.com/careers/india"),
    ("Infosys", "Technology services", "General preparation guide and original practice prompts.", "https://career.infosys.com/"),
    ("Wipro", "Technology services", "General preparation guide and original practice prompts.", "https://careers.wipro.com/careers-home/?locale=en_US"),
    ("Accenture", "Technology and consulting", "General preparation guide and original practice prompts.", "https://www.accenture.com/in-en/careers"),
    ("Cognizant", "Technology services", "General preparation guide and original practice prompts.", "https://careers.cognizant.com/global-en"),
]

COMPANY_QUESTIONS = {
    "TCS": [
        ("How would you remove duplicate integers from an array while preserving the first occurrence order?", "DSA", "Easy", "Scan from left to right, add a value to a seen set, and append it only on its first occurrence.", "The set gives average O(1) membership checks. The scan is O(n) average time and the output plus set use O(n) space."),
        ("A value increases from 80 to 100. What is the percentage increase?", "Aptitude", "Easy", "25%", "The increase is 20. Divide 20 by the original 80 and multiply by 100 to get 25%."),
    ],
    "Infosys": [
        ("How can SQL return the second-highest distinct salary from an Employee table?", "DBMS / SQL", "Medium", "Use DENSE_RANK() over salary in descending order and select rows with rank 2.", "DENSE_RANK assigns equal salaries the same rank and does not skip the next rank, so rank 2 is the second distinct salary."),
        ("What is method overriding in an object-oriented language?", "OOP", "Easy", "A subclass provides its own implementation of an inherited method with a compatible signature.", "Overriding specializes inherited behavior; runtime dispatch can select the subclass implementation for an instance call."),
    ],
    "Wipro": [
        ("What is one key difference between TCP and UDP?", "Computer Networks", "Easy", "TCP provides a reliable ordered byte stream; UDP sends datagrams without TCP's delivery and ordering guarantees.", "TCP uses connection setup, sequencing, acknowledgments, and retransmission. UDP has lower protocol overhead but leaves reliability to the application."),
        ("Given an integer array and a target, how can a hash map help find two values that sum to the target in one pass?", "DSA", "Medium", "For each value x, check whether target - x is already in the map; otherwise store x and its index.", "The map stores prior values, so each lookup and insertion is O(1) average and the scan is O(n) average time."),
    ],
    "Accenture": [
        ("A group has 4 analysts for every 3 developers. If it has 28 people in total, how many are developers?", "Aptitude", "Easy", "12 developers", "There are 7 equal parts, so each part is 28/7 = 4 people. Developers are 3 parts, or 12."),
        ("What should a database do if a transaction fails after changing one row but before finishing its remaining work?", "DBMS", "Easy", "Roll back the transaction so its partial changes are not committed.", "Atomicity makes the transaction all-or-nothing. A failed transaction should not leave only some of its intended changes committed."),
    ],
    "Cognizant": [
        ("What is the main difference between a process and a thread?", "Operating Systems", "Easy", "A process is an executing program with its own address space; threads are execution paths within a process and share that process's address space.", "Threads share process resources such as memory, while each thread has its own execution state and stack."),
        ("When would an interface be useful in object-oriented design?", "OOP", "Easy", "Use an interface to define a contract that different implementations can satisfy.", "Callers can depend on the shared contract while concrete classes provide different implementations."),
    ],
}

GUIDE_TOPICS = ["Data structures and algorithms", "Aptitude and logical reasoning", "DBMS and SQL",
                "Operating systems", "Computer networks", "Object-oriented programming",
                "Communication and project discussion"]
GUIDE_CHECKLIST = ["Review core concepts and practise explaining your reasoning.",
                   "Solve original practice problems in topics you want to strengthen.",
                   "Prepare to discuss one project, your choices, and trade-offs.",
                   "Read role requirements and application instructions on the official careers page."]


def seed_library_content():
    added = {"practice_questions": 0, "companies": 0, "company_questions": 0}
    for key, title, question, subject, topic, difficulty, options, correct, answer, explanation in PRACTICE_QUESTIONS:
        if not PracticeQuestion.query.filter_by(seed_key=key).first():
            db.session.add(PracticeQuestion(seed_key=key, title=title, question=question, subject=subject,
                topic=topic, difficulty=difficulty, options=options, correct_option=correct,
                answer=answer, explanation=explanation))
            added["practice_questions"] += 1
    for name, industry, description, official_website in COMPANIES:
        company = Company.query.filter_by(name=name).first()
        if company is None:
            company = Company(name=name, industry=industry, description=description,
                              official_website=official_website)
            db.session.add(company)
            db.session.flush()
            added["companies"] += 1
        else:
            company.official_website = official_website
        for question, category, difficulty, answer, explanation in COMPANY_QUESTIONS[name]:
            if not CompanyQuestion.query.filter_by(company_id=company.id, question=question).first():
                db.session.add(CompanyQuestion(company_id=company.id, question=question,
                    category=category, difficulty=difficulty, answer=answer,
                    explanation=explanation, question_source="Practice"))
                added["company_questions"] += 1
    db.session.commit()
    return added
