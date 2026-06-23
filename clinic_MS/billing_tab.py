"""
billing_tab.py
----------------
The Billing module: create bills/invoices for patients, mark them as
paid/unpaid, and see a running summary of total billed vs. unpaid amounts.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import database as db
import validators as v
import theme


class BillingTab(ttk.Frame):
    def __init__(self, parent, patients_tab):
        super().__init__(parent, padding=10)

        self.patients_tab = patients_tab
        self.selected_bill_id = None

        self._build_form()
        self._build_summary_bar()
        self._build_table()

        self.refresh_table()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_form(self):
        form_frame = ttk.LabelFrame(self, text="Create Bill", padding=10)
        form_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(form_frame, text="Patient:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.patient_combo = ttk.Combobox(form_frame, width=30, state="readonly")
        self.patient_combo.grid(row=0, column=1, padx=5, pady=5)

        ttk.Button(form_frame, text="Refresh List", command=self.refresh_patient_list)\
            .grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(form_frame, text="Bill Date (YYYY-MM-DD):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.date_entry = ttk.Entry(form_frame, width=15)
        self.date_entry.insert(0, date.today().isoformat())
        self.date_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Description:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.description_entry = ttk.Entry(form_frame, width=50)
        self.description_entry.grid(row=2, column=1, columnspan=2, sticky="w", padx=5, pady=5)

        ttk.Label(form_frame, text="Amount:").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        self.amount_entry = ttk.Entry(form_frame, width=15)
        self.amount_entry.grid(row=3, column=1, sticky="w", padx=5, pady=5)

        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=4, column=0, columnspan=3, pady=(10, 0))

        ttk.Button(btn_frame, text="Create Bill", style="Primary.TButton",
                   command=self.add_bill).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Mark as Paid", style="Success.TButton",
                   command=lambda: self.change_status("Paid")).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Mark as Unpaid",
                   command=lambda: self.change_status("Unpaid")).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Delete Bill", style="Danger.TButton",
                   command=self.delete_bill).pack(side="left", padx=5)

        self.refresh_patient_list()

    def _build_summary_bar(self):
        self.summary_frame = ttk.Frame(self)
        self.summary_frame.pack(fill="x", pady=(0, 5))

        self.summary_label = ttk.Label(self.summary_frame, text="", style="Summary.TLabel")
        self.summary_label.pack(side="left")

        ttk.Button(self.summary_frame, text="Refresh Summary", command=self.refresh_table)\
            .pack(side="right")

    def _build_table(self):
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "patient", "date", "description", "amount", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)

        headings = {"id": "Bill ID", "patient": "Patient", "date": "Date",
                    "description": "Description", "amount": "Amount", "status": "Status"}
        widths = {"id": 50, "patient": 150, "date": 90, "description": 220, "amount": 90, "status": 80}

        for col in columns:
            self.tree.heading(col, text=headings[col], anchor="w")
            self.tree.column(col, width=widths[col], anchor="w")

        theme.style_tree_row_tags(self.tree)
        # Extra tags so paid/unpaid bills get a colored hint at a glance
        self.tree.tag_configure("paid", foreground=theme.COLOR_SUCCESS)
        self.tree.tag_configure("unpaid", foreground=theme.COLOR_WARNING)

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

    def add_bill(self):
        patient_choice = self.patient_combo.get()
        bill_date = self.date_entry.get().strip()
        description = self.description_entry.get().strip()
        amount_str = self.amount_entry.get().strip()

        if not patient_choice:
            messagebox.showwarning("Missing Info", "Please select a patient.")
            return

        ok, msg = v.validate_date(bill_date, field_name="Bill date")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        ok, msg = v.validate_amount(amount_str, field_name="Amount")
        if not ok:
            messagebox.showwarning("Invalid Input", msg)
            return

        amount = float(amount_str)  # safe: validate_amount already confirmed this parses

        try:
            patient_id = int(patient_choice.split(" - ")[0])
        except (ValueError, IndexError):
            messagebox.showerror("Unexpected Error", "Could not identify the selected patient. Please re-select.")
            return

        try:
            db.add_bill(patient_id, bill_date, description, amount)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not create bill.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        messagebox.showinfo("Success", "Bill created.")
        self.description_entry.delete(0, tk.END)
        self.amount_entry.delete(0, tk.END)
        self.refresh_table()

    def change_status(self, new_status):
        if self.selected_bill_id is None:
            messagebox.showwarning("No Selection", "Select a bill from the table first.")
            return
        try:
            db.update_bill_status(self.selected_bill_id, new_status)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not update bill.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return
        self.refresh_table()

    def delete_bill(self):
        if self.selected_bill_id is None:
            messagebox.showwarning("No Selection", "Select a bill from the table first.")
            return
        confirm = messagebox.askyesno("Confirm Delete", "Delete this bill?")
        if not confirm:
            return

        try:
            db.delete_bill(self.selected_bill_id)
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not delete bill.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        self.selected_bill_id = None
        self.refresh_table()

    def _on_row_select(self, event):
        selected = self.tree.focus()
        if not selected:
            return
        values = self.tree.item(selected, "values")
        if values:
            self.selected_bill_id = int(values[0])

    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        try:
            bills = db.get_all_bills()
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not load bills.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        for b in bills:
            status_tag = "paid" if b["paid_status"] == "Paid" else "unpaid"
            self.tree.insert("", "end", values=(
                b["bill_id"], b["full_name"], b["bill_date"],
                b["description"] or "", f"{b['amount']:.2f}", b["paid_status"]
            ), tags=(status_tag,))

        try:
            total_billed, total_unpaid = db.get_billing_summary()
        except db.DatabaseError as e:
            messagebox.showerror("Database Error", f"Could not load billing summary.\n\n{e}")
            return
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Something went wrong:\n\n{e}")
            return

        self.summary_label.config(
            text=f"Total Billed: {total_billed:.2f}    |    Total Unpaid: {total_unpaid:.2f}"
        )
