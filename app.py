import sqlite3

import pandas as pd
import streamlit as st

import database


st.set_page_config(page_title="Student academic records", layout="wide")
database.init_db()

RECORD_FIELDS = [
    "student_id",
    "student_name",
    "email",
    "department",
    "semester",
    "subject",
    "marks_obtained",
    "total_marks",
    "attendance",
    "academic_year",
]

DISPLAY_NAMES = {
    "student_id": "Student ID",
    "student_name": "Student name",
    "email": "Email",
    "department": "Department",
    "semester": "Semester",
    "subject": "Subject",
    "marks_obtained": "Marks obtained",
    "total_marks": "Total marks",
    "attendance": "Attendance (%)",
    "academic_year": "Academic year",
}


def validate_student(student):
    """Return a helpful error message if the submitted record is invalid."""
    for field in RECORD_FIELDS:
        if not str(student[field]).strip():
            return f"{DISPLAY_NAMES[field]} is required."

    if student["total_marks"] <= 0:
        return "Total marks must be greater than zero."
    if student["marks_obtained"] < 0:
        return "Marks obtained cannot be negative."
    if student["marks_obtained"] > student["total_marks"]:
        return "Marks obtained cannot exceed total marks."
    if not 0 <= student["attendance"] <= 100:
        return "Attendance must be between 0 and 100."
    return None


def collect_student_form(prefix, existing=None):
    """Show the shared student fields and return their submitted values."""
    is_existing_record = existing is not None
    existing = existing or {}

    student_id = st.text_input(
        "Student ID",
        value=existing.get("student_id", ""),
        key=f"{prefix}_student_id",
        disabled=is_existing_record,
    )
    student_name = st.text_input(
        "Student Name", value=existing.get("student_name", ""), key=f"{prefix}_name"
    )
    email = st.text_input(
        "Email", value=existing.get("email", ""), key=f"{prefix}_email"
    )
    department = st.text_input(
        "Department",
        value=existing.get("department", ""),
        key=f"{prefix}_department",
    )
    semester = st.number_input(
        "Semester",
        min_value=1,
        max_value=12,
        value=int(existing.get("semester", 1)),
        step=1,
        key=f"{prefix}_semester",
    )
    subject = st.text_input(
        "Subject", value=existing.get("subject", ""), key=f"{prefix}_subject"
    )
    marks_obtained = st.number_input(
        "Marks Obtained",
        min_value=0.0,
        value=float(existing.get("marks_obtained", 0.0)),
        step=1.0,
        key=f"{prefix}_marks",
    )
    total_marks = st.number_input(
        "Total Marks",
        min_value=0.01,
        value=float(existing.get("total_marks", 100.0)),
        step=1.0,
        key=f"{prefix}_total",
    )
    attendance = st.number_input(
        "Attendance (%)",
        min_value=0.0,
        max_value=100.0,
        value=float(existing.get("attendance", 0.0)),
        step=1.0,
        key=f"{prefix}_attendance",
    )
    academic_year = st.text_input(
        "Academic Year",
        value=existing.get("academic_year", ""),
        placeholder="For example, 2025-2026",
        key=f"{prefix}_year",
    )

    return {
        "student_id": student_id.strip(),
        "student_name": student_name.strip(),
        "email": email.strip(),
        "department": department.strip(),
        "semester": semester,
        "subject": subject.strip(),
        "marks_obtained": marks_obtained,
        "total_marks": total_marks,
        "attendance": attendance,
        "academic_year": academic_year.strip(),
    }


def display_records(records):
    """Show records as a readable pandas table."""
    if not records:
        st.info("No student records found.")
        return

    frame = pd.DataFrame(records).rename(columns=DISPLAY_NAMES)
    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
        alt="Student academic records",
    )


def show_dashboard():
    st.title("Student academic dashboard")
    st.caption("An overview of the saved academic records.")
    records = database.get_students()

    if not records:
        st.info("No records yet. Add a student record to see dashboard statistics.")
        return

    frame = pd.DataFrame(records)
    total_students = len(frame)
    average_marks = frame["marks_obtained"].mean()
    highest_marks = frame["marks_obtained"].max()
    average_attendance = frame["attendance"].mean()

    first_row = st.columns(4)
    first_row[0].metric("Total students", f"{total_students:,}")
    first_row[1].metric("Average marks", f"{average_marks:.1f}")
    first_row[2].metric("Highest marks", f"{highest_marks:g}")
    first_row[3].metric("Average attendance", f"{average_attendance:.1f}%")

    st.subheader("Students by department")
    department_counts = (
        frame.groupby("department")
        .size()
        .rename("Students")
        .sort_values(ascending=False)
    )
    department_chart_data = department_counts.rename_axis("Department").reset_index()
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "dataset": {"source": department_chart_data},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "name": "Students"},
            "series": [
                {
                    "type": "bar",
                    "encode": {"x": "Department", "y": "Students"},
                }
            ],
        },
        alt="Student counts by department",
    )
    st.caption("Each student ID represents one saved academic record.")


def show_add_page():
    st.title("Add student record")
    st.write("Enter the student's academic details below.")

    with st.form("add_student_form"):
        student = collect_student_form("add")
        submitted = st.form_submit_button("Add student", type="primary")

    if submitted:
        error = validate_student(student)
        if error:
            st.error(error)
        else:
            try:
                database.add_student(student)
            except sqlite3.IntegrityError:
                st.error("That Student ID already exists. Please use a unique ID.")
            except sqlite3.Error as error:
                st.error(f"Could not save the student record: {error}")
            else:
                st.success("Student record added successfully.")


def show_view_page():
    st.title("View student records")
    st.write("Search by student ID or name, then narrow the results with filters.")

    records = database.get_students()
    departments = sorted({record["department"] for record in records})
    semesters = sorted({record["semester"] for record in records})

    search_column, department_column, semester_column = st.columns([2, 1, 1])
    search_term = search_column.text_input(
        "Search student ID or name", placeholder="Type an ID or name"
    )
    selected_department = department_column.selectbox(
        "Department", ["All"] + departments
    )
    selected_semester = semester_column.selectbox("Semester", ["All"] + semesters)

    filtered_records = database.get_students(
        search_term=search_term,
        department="" if selected_department == "All" else selected_department,
        semester=None if selected_semester == "All" else selected_semester,
    )
    st.caption(f"{len(filtered_records)} record(s)")
    display_records(filtered_records)


def show_update_page():
    st.title("Update student record")
    student_id = st.text_input("Search by student ID", key="update_search_id").strip()

    if not student_id:
        st.info("Enter a Student ID to find the record you want to update.")
        return

    existing = database.get_student(student_id)
    if existing is None:
        st.warning("No student record found with that ID.")
        return

    st.write("Edit the details below, then save your changes.")
    with st.form(f"update_form_{student_id}"):
        student = collect_student_form(f"update_{student_id}", existing)
        submitted = st.form_submit_button("Update record", type="primary")

    if submitted:
        error = validate_student(student)
        if error:
            st.error(error)
        else:
            try:
                updated = database.update_student(student_id, student)
            except sqlite3.Error as error:
                st.error(f"Could not update the student record: {error}")
            else:
                if updated:
                    st.success("Student record updated successfully.")
                else:
                    st.error("The student record no longer exists.")


def show_delete_page():
    st.title("Delete student record")
    student_id = st.text_input("Search by student ID", key="delete_search_id").strip()

    if not student_id:
        st.info("Enter a Student ID to review the record before deleting it.")
        return

    existing = database.get_student(student_id)
    if existing is None:
        st.warning("No student record found with that ID.")
        return

    st.warning("Review this record carefully. Deletion cannot be undone.")
    display_records([existing])

    with st.form(f"delete_form_{student_id}"):
        confirmed = st.checkbox(
            "I confirm that I want to permanently delete this record."
        )
        submitted = st.form_submit_button("Delete record", type="primary")

    if submitted:
        if not confirmed:
            st.error("Please confirm deletion before continuing.")
        else:
            try:
                deleted = database.delete_student(student_id)
            except sqlite3.Error as error:
                st.error(f"Could not delete the student record: {error}")
            else:
                if deleted:
                    st.success("Student record deleted successfully.")
                else:
                    st.error("The student record no longer exists.")


def main():
    st.sidebar.title("Student Records")
    page = st.sidebar.radio(
        "Navigation",
        ["Dashboard", "Add", "View", "Update", "Delete"],
    )

    if page == "Dashboard":
        show_dashboard()
    elif page == "Add":
        show_add_page()
    elif page == "View":
        show_view_page()
    elif page == "Update":
        show_update_page()
    else:
        show_delete_page()


main()