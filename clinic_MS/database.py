"""
database.py
------------
Handles all database setup and operations for the Clinic Health Management System.

Keeping database logic in its own file (separate from the Tkinter UI code) is
good practice: it makes the code easier to read, test, and modify later.

ERROR HANDLING APPROACH
------------------------
Every function in this file can raise a DatabaseError if something goes
wrong (disk full, corrupted database, locked file, invalid SQL, etc).
We catch the underlying sqlite3.Error and re-raise it as our own
DatabaseError with a friendlier message. This means the UI code (the
*_tab.py files) only ever needs to catch ONE exception type, instead of
needing to know about SQLite's internal exception classes.
"""

import sqlite3
import os
from contextlib import contextmanager

DB_NAME = os.path.join(os.path.dirname(__file__), "clinic.db")


class DatabaseError(Exception):
    """Raised whenever a database operation fails.

    UI code should catch this (not sqlite3.Error directly) and show the
    user a friendly message via messagebox.
    """
    pass


@contextmanager
def get_connection():
    """Context manager that opens a connection, yields it, and guarantees
    it gets closed afterward — even if an error occurs.

    Usage:
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute(...)
            conn.commit()

    Any sqlite3.Error raised inside the `with` block is caught here and
    re-raised as a DatabaseError, so callers only need to catch one thing.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.row_factory = sqlite3.Row  # lets us access columns by name, e.g. row["name"]
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
    except sqlite3.Error as e:
        # Something went wrong talking to the database — wrap it in our
        # own exception type so calling code has a single, predictable
        # exception to catch.
        raise DatabaseError(f"Database error: {e}") from e
    finally:
        if conn is not None:
            conn.close()


def initialize_database():
    """Create all required tables if they don't already exist.

    Call this once when the app starts. CREATE TABLE IF NOT EXISTS means
    it's safe to call every time the app launches.

    Raises DatabaseError if the database file can't be created/opened
    (e.g. folder is read-only, disk is full).
    """
    with get_connection() as conn:
        cur = conn.cursor()

        # --- Patients table ---
        cur.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                phone TEXT,
                address TEXT,
                registered_on TEXT
            )
        """)

        # --- Appointments table ---
        # patient_id links back to the patients table (a "foreign key" relationship)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                reason TEXT,
                status TEXT DEFAULT 'Scheduled',
                FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
            )
        """)

        # --- Medical records table ---
        cur.execute("""
            CREATE TABLE IF NOT EXISTS medical_records (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                visit_date TEXT NOT NULL,
                diagnosis TEXT,
                prescription TEXT,
                notes TEXT,
                FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
            )
        """)

        # --- Billing table ---
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bills (
                bill_id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                bill_date TEXT NOT NULL,
                description TEXT,
                amount REAL NOT NULL,
                paid_status TEXT DEFAULT 'Unpaid',
                FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
            )
        """)

        conn.commit()


# ============================================================
# PATIENT OPERATIONS
# ============================================================

def add_patient(full_name, age, gender, phone, address, registered_on):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO patients (full_name, age, gender, phone, address, registered_on)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (full_name, age, gender, phone, address, registered_on))
        conn.commit()
        return cur.lastrowid


def update_patient(patient_id, full_name, age, gender, phone, address):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            UPDATE patients
            SET full_name = ?, age = ?, gender = ?, phone = ?, address = ?
            WHERE patient_id = ?
        """, (full_name, age, gender, phone, address, patient_id))
        if cur.rowcount == 0:
            # No row matched this patient_id — likely it was deleted by
            # someone else in the meantime, or an invalid ID slipped through.
            raise DatabaseError(f"No patient found with ID {patient_id}. It may have been deleted.")
        conn.commit()


def delete_patient(patient_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM patients WHERE patient_id = ?", (patient_id,))
        if cur.rowcount == 0:
            raise DatabaseError(f"No patient found with ID {patient_id}. It may already be deleted.")
        conn.commit()


def get_all_patients(search_term=None):
    """Return all patients, optionally filtered by name (case-insensitive)."""
    with get_connection() as conn:
        cur = conn.cursor()
        if search_term:
            cur.execute("""
                SELECT * FROM patients
                WHERE full_name LIKE ?
                ORDER BY full_name
            """, (f"%{search_term}%",))
        else:
            cur.execute("SELECT * FROM patients ORDER BY full_name")
        return cur.fetchall()


def get_patient_by_id(patient_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM patients WHERE patient_id = ?", (patient_id,))
        return cur.fetchone()


# ============================================================
# APPOINTMENT OPERATIONS
# ============================================================

def add_appointment(patient_id, appointment_date, appointment_time, reason):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO appointments (patient_id, appointment_date, appointment_time, reason, status)
            VALUES (?, ?, ?, ?, 'Scheduled')
        """, (patient_id, appointment_date, appointment_time, reason))
        conn.commit()
        return cur.lastrowid


def update_appointment_status(appointment_id, new_status):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            UPDATE appointments SET status = ? WHERE appointment_id = ?
        """, (new_status, appointment_id))
        if cur.rowcount == 0:
            raise DatabaseError(f"No appointment found with ID {appointment_id}.")
        conn.commit()


def delete_appointment(appointment_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM appointments WHERE appointment_id = ?", (appointment_id,))
        if cur.rowcount == 0:
            raise DatabaseError(f"No appointment found with ID {appointment_id}.")
        conn.commit()


def get_all_appointments(date_filter=None):
    """Return appointments joined with patient names, so the UI doesn't
    need to look up patient names separately. Optionally filter by date.
    """
    with get_connection() as conn:
        cur = conn.cursor()
        if date_filter:
            cur.execute("""
                SELECT a.appointment_id, a.patient_id, p.full_name, a.appointment_date,
                       a.appointment_time, a.reason, a.status
                FROM appointments a
                JOIN patients p ON a.patient_id = p.patient_id
                WHERE a.appointment_date = ?
                ORDER BY a.appointment_time
            """, (date_filter,))
        else:
            cur.execute("""
                SELECT a.appointment_id, a.patient_id, p.full_name, a.appointment_date,
                       a.appointment_time, a.reason, a.status
                FROM appointments a
                JOIN patients p ON a.patient_id = p.patient_id
                ORDER BY a.appointment_date, a.appointment_time
            """)
        return cur.fetchall()


# ============================================================
# MEDICAL RECORD OPERATIONS
# ============================================================

def add_medical_record(patient_id, visit_date, diagnosis, prescription, notes):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO medical_records (patient_id, visit_date, diagnosis, prescription, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (patient_id, visit_date, diagnosis, prescription, notes))
        conn.commit()
        return cur.lastrowid


def get_records_for_patient(patient_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT * FROM medical_records
            WHERE patient_id = ?
            ORDER BY visit_date DESC
        """, (patient_id,))
        return cur.fetchall()


def delete_medical_record(record_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM medical_records WHERE record_id = ?", (record_id,))
        if cur.rowcount == 0:
            raise DatabaseError(f"No medical record found with ID {record_id}.")
        conn.commit()


# ============================================================
# BILLING OPERATIONS
# ============================================================

def add_bill(patient_id, bill_date, description, amount):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bills (patient_id, bill_date, description, amount, paid_status)
            VALUES (?, ?, ?, ?, 'Unpaid')
        """, (patient_id, bill_date, description, amount))
        conn.commit()
        return cur.lastrowid


def update_bill_status(bill_id, new_status):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE bills SET paid_status = ? WHERE bill_id = ?", (new_status, bill_id))
        if cur.rowcount == 0:
            raise DatabaseError(f"No bill found with ID {bill_id}.")
        conn.commit()


def get_all_bills():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT b.bill_id, b.patient_id, p.full_name, b.bill_date,
                   b.description, b.amount, b.paid_status
            FROM bills b
            JOIN patients p ON b.patient_id = p.patient_id
            ORDER BY b.bill_date DESC
        """)
        return cur.fetchall()


def get_bills_for_patient(patient_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM bills WHERE patient_id = ? ORDER BY bill_date DESC", (patient_id,))
        return cur.fetchall()


def delete_bill(bill_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM bills WHERE bill_id = ?", (bill_id,))
        if cur.rowcount == 0:
            raise DatabaseError(f"No bill found with ID {bill_id}.")
        conn.commit()


def get_billing_summary():
    """Returns total billed and total unpaid, for a simple dashboard figure."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COALESCE(SUM(amount), 0) FROM bills")
        total_billed = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(amount), 0) FROM bills WHERE paid_status = 'Unpaid'")
        total_unpaid = cur.fetchone()[0]
        return total_billed, total_unpaid
