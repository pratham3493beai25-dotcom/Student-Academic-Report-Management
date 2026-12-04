import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


DB_PATH = Path(__file__).with_name("students.db")


@contextmanager
def _connection():
    """Open a database connection and always close it after use."""
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        with connection:
            yield connection


def init_db():
    """Create the student records table the first time the app runs."""
    with _connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                student_name TEXT NOT NULL,
                email TEXT NOT NULL,
                department TEXT NOT NULL,
                semester INTEGER NOT NULL,
                subject TEXT NOT NULL,
                marks_obtained REAL NOT NULL CHECK (marks_obtained >= 0),
                total_marks REAL NOT NULL CHECK (total_marks > 0),
                attendance REAL NOT NULL CHECK (attendance BETWEEN 0 AND 100),
                academic_year TEXT NOT NULL,
                CHECK (marks_obtained <= total_marks)
            )
            """
        )


def add_student(student):
    """Add one student record. Duplicate IDs raise sqlite3.IntegrityError."""
    with _connection() as connection:
        connection.execute(
            """
            INSERT INTO students (
                student_id, student_name, email, department, semester, subject,
                marks_obtained, total_marks, attendance, academic_year
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student["student_id"],
                student["student_name"],
                student["email"],
                student["department"],
                student["semester"],
                student["subject"],
                student["marks_obtained"],
                student["total_marks"],
                student["attendance"],
                student["academic_year"],
            ),
        )


def get_students(search_term="", department="", semester=None):
    """Read records, optionally filtering by text, department, and semester."""
    conditions = []
    parameters = []

    if search_term.strip():
        pattern = f"%{search_term.strip()}%"
        conditions.append(
            "(student_id LIKE ? COLLATE NOCASE "
            "OR student_name LIKE ? COLLATE NOCASE)"
        )
        parameters.extend((pattern, pattern))

    if department:
        conditions.append("department = ?")
        parameters.append(department)

    if semester is not None:
        conditions.append("semester = ?")
        parameters.append(semester)

    query = "SELECT * FROM students"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY student_name COLLATE NOCASE, student_id"

    with _connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [dict(row) for row in rows]


def get_student(student_id):
    """Find one record by its unique student ID."""
    with _connection() as connection:
        row = connection.execute(
            "SELECT * FROM students WHERE student_id = ?",
            (student_id.strip(),),
        ).fetchone()
    return dict(row) if row else None


def update_student(student_id, student):
    """Update a record and return whether a matching ID was found."""
    with _connection() as connection:
        cursor = connection.execute(
            """
            UPDATE students
            SET student_name = ?, email = ?, department = ?, semester = ?,
                subject = ?, marks_obtained = ?, total_marks = ?,
                attendance = ?, academic_year = ?
            WHERE student_id = ?
            """,
            (
                student["student_name"],
                student["email"],
                student["department"],
                student["semester"],
                student["subject"],
                student["marks_obtained"],
                student["total_marks"],
                student["attendance"],
                student["academic_year"],
                student_id.strip(),
            ),
        )
    return cursor.rowcount > 0


def delete_student(student_id):
    """Delete a record and return whether a matching ID was found."""
    with _connection() as connection:
        cursor = connection.execute(
            "DELETE FROM students WHERE student_id = ?",
            (student_id.strip(),),
        )
    return cursor.rowcount > 0