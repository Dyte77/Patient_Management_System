"""
appointments_tab.py
--------------------
The Appointments module: schedule new appointments for existing patients,
filter appointments by date, and update their status (Scheduled / Completed
/ Cancelled).
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import database as db
import validators as v
import theme


class AppointmentsTab(ttk.Frame):
    def __init__(self, parent, patients_tab):
        super().__init__(parent, padding=10)

        # We keep a reference to the PatientsTab so we can reuse its
        # get_patient_choices() helper instead of duplicating that logic.
        self.patients_tab = patients_tab
        self.selected_appointment_id = None

        self._build_form()
        self._build_filter_bar()
        self._build_table()

        self.refresh_table()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_form(self):
        form_frame = ttk.LabelFrame(self, text="Schedule Appointment", padding=10)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Patient:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.patient_combo = ttk.Combobox(form_frame, width=30, state="readonly")
        self.patient_combo.grid(row=0, column=1, padx=5, pady=5)

        ttk.Button(form_frame, text="Refresh List", command=self.refresh_patient_list)\
            .grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(form_frame, text="Date (YYYY-MM-DD):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.date_entry = ttk.Entry(form_frame, width=15)
        self.date_entry.insert(0, date.today().isoformat())
        self.date_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Time (HH:MM):").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.time_entry = ttk.Entry(form_frame, width=10)
        self.time_entry.grid(row=1, column=3, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Reason:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.reason_entry = ttk.Entry(form_frame, width=50)
        self.reason_entry.grid(row=2, column=1, columnspan=3, sticky="w", padx=5, pady=5)

        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=(10, 0))

        ttk.Button(btn_frame, text="Schedule Appointment", style="Primary.TButton",
                   command=self.add_appointment).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Mark Completed", style="Success.TButton",
                   command=lambda: self.change_status("Completed")).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Cancel Appointment",
                   command=lambda: self.change_status("Cancelled")).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Delete Entry", style="Danger.TButton",
                   command=self.delete_appointment).pack(side="left", padx=5)

        self.refresh_patient_list()

    def _build_filter_bar(self):
        filter_frame = ttk.Frame(self)
        filter_frame.pack(fill="x", pady=(0, 5))

        ttk.Label(filter_frame, text="Filter by date (YYYY-MM-DD):").pack(side="left", padx=(0, 5))
        self.filter_entry = ttk.Entry(filter_frame, width=15)
        self.filter_entry.pack(side="left", padx=(0, 5))

        ttk.Button(filter_frame, text="Apply Filter", command=self.refresh_table).pack(side="left", padx=5)
        ttk.Button(filter_frame, text="Show All", command=self._clear_filter).pack(side="left")

    def _build_table(self):
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "patient", "date", "time", "reason", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)

        headings = {"id": "ID", "patient": "Patient", "date": "Date",
                    "time": "Time", "reason": "Reason", "status": "Status"}
        widths = {"id": 40, "patient": 150, "date": 90, "time": 70, "reason": 220, "status": 90}

        for col in columns:
            self.tree.heading(col, text=headings[col], anchor="w")
            self.tree.column(col, width=widths[col], anchor="w")

        theme.style_tree_row_tags(self.tree)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def refresh_patient_list(self):
        """Repopulate the patient dropdown — call this whenever patients change."""
        self.patient_combo["values"] = self.patients_tab.get_patient_choices()

    def add_appointment(self):
        patient_choice = self.patient_combo.get()
        appt_date = self.date_entry.get().strip()
        appt_time = self.time_entry.get().strip()
        reason = self.reason_entry.get().strip()

        if not patient_choice:
            messagebox.showwarning("Missing Info", "Please select a patient.")
            return

        # Appointments should be today or in the future, not backdated.
        ok, msg = v.validate_date(appt_date, allow_past=False, field_name="Appointment date")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        ok, msg = v.validate_time(appt_time, "Appointment time")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        # patient_choice looks like "3 - Jane Doe" -> extract the ID part.
        # Wrapped in try/except in case the dropdown text is ever malformed.
        try:
            patient_id = int(patient_choice.split(" - ")[0])
        except (ValueError, IndexError):
            messagebox.showerror("Unexpected Error", "Could not identify the selected patient. Please re-select.")
            return

        try:
            db.add_appointment(patient_id, appt_date, appt_time, reason)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not schedule appointment.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        messagebox.showinfo("Success", "Appointment scheduled.")
        self.reason_entry.delete(0, tk.END)
        self.refresh_table()

    def change_status(self, new_status):
        if self.selected_appointment_id is None:
            messagebox.showwarning("No Selection", "Select an appointment from the table first.")
            return
        try:
            db.update_appointment_status(self.selected_appointment_id, new_status)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not update appointment.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return
        self.refresh_table()

    def delete_appointment(self):
        if self.selected_appointment_id is None:
            messagebox.showwarning("No Selection", "Select an appointment from the table first.")
            return
        confirm = messagebox.askyesno("Confirm Delete", "Delete this appointment entry?")
        if not confirm:
            return

        try:
            db.delete_appointment(self.selected_appointment_id)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not delete appointment.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        self.selected_appointment_id = None
        self.refresh_table()

    def _clear_filter(self):
        self.filter_entry.delete(0, tk.END)
        self.refresh_table()

    def _on_row_select(self, event):
        selected = self.tree.focus()
        if not selected:
            return
        values = self.tree.item(selected, "values")
        if values:
            self.selected_appointment_id = int(values[0])

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        date_filter = self.filter_entry.get().strip()

        # The filter is optional, but if the user typed something, it must
        # be a real date — otherwise we'd silently show zero results, which
        # is confusing (looks like "no appointments" instead of "bad filter").
        if date_filter:
            ok, msg = v.validate_date(date_filter, field_name="Filter date")
            if not ok:
                messagebox.showwarning("Invalid Filter", msg)
                return

        try:
            appointments = db.get_all_appointments(date_filter if date_filter else None)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not load appointments.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        for a in appointments:
            self.tree.insert("", "end", values=(
                a["appointment_id"], a["full_name"], a["appointment_date"],
                a["appointment_time"], a["reason"] or "", a["status"]
            ))

        theme.apply_row_stripes(self.tree)
