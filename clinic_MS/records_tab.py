"""
records_tab.py
----------------
The Medical Records module: select a patient, view their full visit
history, and add new visit records (diagnosis, prescription, notes).

This represents a simplified Electronic Health Record (EHR) feature.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import database as db
import validators as v
import theme


class RecordsTab(ttk.Frame):
    def __init__(self, parent, patients_tab):
        super().__init__(parent, padding=10)

        self.patients_tab = patients_tab
        self.selected_record_id = None

        self._build_patient_selector()
        self._build_form()
        self._build_table()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_patient_selector(self):
        selector_frame = ttk.LabelFrame(self, text="Select Patient", padding=10)
        selector_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(selector_frame, text="Patient:").pack(side="left", padx=(0, 5))
        self.patient_combo = ttk.Combobox(selector_frame, width=30, state="readonly")
        self.patient_combo.pack(side="left", padx=(0, 5))
        self.patient_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_table())

        ttk.Button(selector_frame, text="Refresh List", command=self.refresh_patient_list)\
            .pack(side="left", padx=5)

        self.refresh_patient_list()

    def _build_form(self):
        form_frame = ttk.LabelFrame(self, text="Add Visit Record", padding=10)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Visit Date (YYYY-MM-DD):").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.visit_date_entry = ttk.Entry(form_frame, width=15)
        self.visit_date_entry.insert(0, date.today().isoformat())
        self.visit_date_entry.grid(row=0, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Diagnosis:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.diagnosis_entry = ttk.Entry(form_frame, width=50)
        self.diagnosis_entry.grid(row=1, column=1, columnspan=3, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Prescription:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.prescription_entry = ttk.Entry(form_frame, width=50)
        self.prescription_entry.grid(row=2, column=1, columnspan=3, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Notes:").grid(row=3, column=0, sticky="nw", padx=5, pady=5)
        self.notes_text = tk.Text(form_frame, width=50, height=4)
        self.notes_text.grid(row=3, column=1, columnspan=3, sticky="w", padx=5, pady=5)

        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=4, column=0, columnspan=4, pady=(10, 0))

        ttk.Button(btn_frame, text="Add Record", style="Primary.TButton",
                   command=self.add_record).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Delete Selected Record", style="Danger.TButton",
                   command=self.delete_record).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Clear Form", command=self.clear_form).pack(side="left", padx=5)

    def _build_table(self):
        table_frame = ttk.LabelFrame(self, text="Visit History", padding=10)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "date", "diagnosis", "prescription", "notes")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)

        headings = {"id": "ID", "date": "Visit Date", "diagnosis": "Diagnosis",
                    "prescription": "Prescription", "notes": "Notes"}
        widths = {"id": 40, "date": 90, "diagnosis": 180, "prescription": 180, "notes": 220}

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
        self.patient_combo["values"] = self.patients_tab.get_patient_choices()

    def _get_selected_patient_id(self):
        choice = self.patient_combo.get()
        if not choice:
            return None
        try:
            return int(choice.split(" - ")[0])
        except (ValueError, IndexError):
            # Defensive: shouldn't normally happen since we control the
            # dropdown's contents, but guards against any unexpected text.
            return None

    def add_record(self):
        patient_id = self._get_selected_patient_id()
        if patient_id is None:
            messagebox.showwarning("No Patient Selected", "Please select a patient first.")
            return

        visit_date = self.visit_date_entry.get().strip()
        diagnosis = self.diagnosis_entry.get().strip()
        prescription = self.prescription_entry.get().strip()
        notes = self.notes_text.get("1.0", tk.END).strip()

        # Visit date shouldn't be in the future — you can't have a record
        # of a visit that hasn't happened yet.
        ok, msg = v.validate_date(visit_date, allow_future=False, field_name="Visit date")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        try:
            db.add_medical_record(patient_id, visit_date, diagnosis, prescription, notes)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not save medical record.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        messagebox.showinfo("Success", "Medical record added.")
        self.clear_form()
        self.refresh_table()

    def delete_record(self):
        if self.selected_record_id is None:
            messagebox.showwarning("No Selection", "Select a record from the table first.")
            return
        confirm = messagebox.askyesno("Confirm Delete", "Delete this medical record?")
        if not confirm:
            return

        try:
            db.delete_medical_record(self.selected_record_id)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not delete record.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        self.selected_record_id = None
        self.refresh_table()

    def clear_form(self):
        self.selected_record_id = None
        self.diagnosis_entry.delete(0, tk.END)
        self.prescription_entry.delete(0, tk.END)
        self.notes_text.delete("1.0", tk.END)

    def _on_row_select(self, event):
        selected = self.tree.focus()
        if not selected:
            return
        values = self.tree.item(selected, "values")
        if values:
            self.selected_record_id = int(values[0])

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        patient_id = self._get_selected_patient_id()
        if patient_id is None:
            return

        try:
            records = db.get_records_for_patient(patient_id)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not load medical records.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        for r in records:
            # Truncate long notes for display in the table
            notes_preview = (r["notes"] or "")[:60]
            self.tree.insert("", "end", values=(
                r["record_id"], r["visit_date"], r["diagnosis"] or "",
                r["prescription"] or "", notes_preview
            ))

        theme.apply_row_stripes(self.tree)
