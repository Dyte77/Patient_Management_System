"""
patients_tab.py
----------------
The Patients module: register new patients, search existing ones,
edit their details, or remove them.

This file defines a single class, PatientsTab, which is a Frame that
gets placed inside a tab of the main notebook (see main.py).
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import database as db
import validators as v
import theme


class PatientsTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)

        # Track which patient is currently selected in the table (for edit/delete)
        self.selected_patient_id = None

        self._build_form()
        self._build_search_bar()
        self._build_table()

        # Loading the table can fail if the database is unreachable, so this
        # is wrapped too — even though it's unlikely right after startup.
        self.refresh_table()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_form(self):
        """Top section: form fields to add or edit a patient."""
        form_frame = ttk.LabelFrame(self, text="Patient Details", padding=10)
        form_frame.pack(fill="x", pady=(0, 10))

        # Using a grid layout inside the form for clean alignment
        ttk.Label(form_frame, text="Full Name:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.name_entry = ttk.Entry(form_frame, width=30)
        self.name_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Age:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.age_entry = ttk.Entry(form_frame, width=10)
        self.age_entry.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(form_frame, text="Gender:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.gender_combo = ttk.Combobox(form_frame, values=["Male", "Female", "Other"],
                                          width=27, state="readonly")
        self.gender_combo.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Phone:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.phone_entry = ttk.Entry(form_frame, width=20)
        self.phone_entry.grid(row=1, column=3, padx=5, pady=5)

        ttk.Label(form_frame, text="Address:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.address_entry = ttk.Entry(form_frame, width=50)
        self.address_entry.grid(row=2, column=1, columnspan=3, sticky="w", padx=5, pady=5)

        # Buttons row
        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=(10, 0))

        ttk.Button(btn_frame, text="Add Patient", style="Primary.TButton",
                   command=self.add_patient).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Update Selected", style="Success.TButton",
                   command=self.update_patient).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Delete Selected", style="Danger.TButton",
                   command=self.delete_patient).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Clear Form",
                   command=self.clear_form).pack(side="left", padx=5)

    def _build_search_bar(self):
        search_frame = ttk.Frame(self)
        search_frame.pack(fill="x", pady=(0, 5))

        ttk.Label(search_frame, text="Search by name:").pack(side="left", padx=(0, 5))
        self.search_entry = ttk.Entry(search_frame, width=30)
        self.search_entry.pack(side="left", padx=(0, 5))
        # Live search: refresh the table every time a key is released in the search box
        self.search_entry.bind("<KeyRelease>", lambda e: self.refresh_table())

        ttk.Button(search_frame, text="Clear Search", command=self._clear_search).pack(side="left")

    def _build_table(self):
        """The list of patients, shown as a ttk.Treeview (Tkinter's table widget)."""
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "name", "age", "gender", "phone", "address", "registered_on")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)

        headings = {
            "id": "ID", "name": "Full Name", "age": "Age", "gender": "Gender",
            "phone": "Phone", "address": "Address", "registered_on": "Registered On"
        }
        widths = {"id": 40, "name": 150, "age": 50, "gender": 70,
                  "phone": 100, "address": 200, "registered_on": 100}

        for col in columns:
            self.tree.heading(col, text=headings[col], anchor="w")
            self.tree.column(col, width=widths[col], anchor="w")

        # Alternating row colors (zebra striping) for readability
        theme.style_tree_row_tags(self.tree)

        # Scrollbar for the table
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # When a row is clicked, load its data into the form (for editing)
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    # ------------------------------------------------------------------
    # Event handlers / actions
    # ------------------------------------------------------------------

    def add_patient(self):
        name = self.name_entry.get().strip()
        age = self.age_entry.get().strip()
        gender = self.gender_combo.get()
        phone = self.phone_entry.get().strip()
        address = self.address_entry.get().strip()

        # --- Validation: run every check, collect the first failure ---
        ok, msg = v.validate_required_text(name, "Full name")
        if not ok:
            messagebox.showwarning("Missing Info", msg)
            return

        ok, msg = v.validate_age(age, "Age")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        ok, msg = v.validate_phone(phone, "Phone number")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        today = date.today().isoformat()

        # --- Database call wrapped in try/except: the UI should never
        # crash just because a database operation failed. ---
        try:
            db.add_patient(name, age or None, gender, phone, address, today)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not save patient.\n\n{e}")
            return
        except Exception as e:
            # Catch-all for anything truly unexpected, so the app never
            # crashes silently — the user always gets told something went wrong.
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        messagebox.showinfo("Success", f"Patient '{name}' registered successfully.")
        self.clear_form()
        self.refresh_table()

    def update_patient(self):
        if self.selected_patient_id is None:
            messagebox.showwarning("No Selection", "Select a patient from the table first.")
            return

        name = self.name_entry.get().strip()
        age = self.age_entry.get().strip()
        gender = self.gender_combo.get()
        phone = self.phone_entry.get().strip()
        address = self.address_entry.get().strip()

        ok, msg = v.validate_required_text(name, "Full name")
        if not ok:
            messagebox.showwarning("Missing Info", msg)
            return

        ok, msg = v.validate_age(age, "Age")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        ok, msg = v.validate_phone(phone, "Phone number")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        try:
            db.update_patient(self.selected_patient_id, name, age or None, gender, phone, address)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not update patient.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        messagebox.showinfo("Success", "Patient details updated.")
        self.clear_form()
        self.refresh_table()

    def delete_patient(self):
        if self.selected_patient_id is None:
            messagebox.showwarning("No Selection", "Select a patient from the table first.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Deleting this patient does NOT delete their appointments, records, or bills.\n"
            "Are you sure you want to continue?"
        )
        if not confirm:
            return

        try:
            db.delete_patient(self.selected_patient_id)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not delete patient.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        messagebox.showinfo("Deleted", "Patient removed.")
        self.clear_form()
        self.refresh_table()

    def clear_form(self):
        self.selected_patient_id = None
        self.name_entry.delete(0, tk.END)
        self.age_entry.delete(0, tk.END)
        self.gender_combo.set("")
        self.phone_entry.delete(0, tk.END)
        self.address_entry.delete(0, tk.END)

    def _clear_search(self):
        self.search_entry.delete(0, tk.END)
        self.refresh_table()

    def _on_row_select(self, event):
        """Load the selected row's data into the form fields for editing."""
        selected = self.tree.focus()
        if not selected:
            return
        values = self.tree.item(selected, "values")
        if not values:
            return

        self.selected_patient_id = int(values[0])
        self.name_entry.delete(0, tk.END)
        self.name_entry.insert(0, values[1])
        self.age_entry.delete(0, tk.END)
        self.age_entry.insert(0, values[2])
        self.gender_combo.set(values[3])
        self.phone_entry.delete(0, tk.END)
        self.phone_entry.insert(0, values[4])
        self.address_entry.delete(0, tk.END)
        self.address_entry.insert(0, values[5])

    def refresh_table(self):
        """Reload the table from the database, applying any active search filter."""
        for row in self.tree.get_children():
            self.tree.delete(row)

        search_term = self.search_entry.get().strip()

        try:
            patients = db.get_all_patients(search_term if search_term else None)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not load patients.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        for p in patients:
            self.tree.insert("", "end", values=(
                p["patient_id"], p["full_name"], p["age"] or "", p["gender"] or "",
                p["phone"] or "", p["address"] or "", p["registered_on"] or ""
            ))

        theme.apply_row_stripes(self.tree)

    def get_patient_choices(self):
        """Utility used by other tabs (Appointments, Records, Billing) to
        populate a dropdown of 'ID - Name' for selecting a patient.

        Returns an empty list (rather than raising) if the database call
        fails, so a transient error here doesn't crash whichever other
        tab is calling this helper. The other tab will simply show an
        empty dropdown, which is a safe fallback.
        """
        try:
            patients = db.get_all_patients()
        except db.DatabaseError:
            return []
        return [f"{p['patient_id']} - {p['full_name']}" for p in patients]
