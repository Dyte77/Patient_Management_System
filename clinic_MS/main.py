"""
main.py
--------
Entry point for the Clinic Health Management System.

This file:
1. Initializes the SQLite database (creating tables if needed), with
   error handling in case the database can't be created/opened.
2. Applies the app-wide color/font theme (see theme.py).
3. Builds the main Tkinter window with:
   - A menu bar (File / Patients / Appointments / Records / Billing / Help)
     so the app can be fully navigated without clicking tabs.
   - A colored header bar showing the app name.
   - A tabbed interface (ttk.Notebook) with four modules.

Run with:  python main.py
"""

import sys
import tkinter as tk
from tkinter import ttk, messagebox

import database as db
import theme
from patients_tab import PatientsTab
from appointments_tab import AppointmentsTab
from records_tab import RecordsTab
from billing_tab import BillingTab


class ClinicApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Clinic Health Management System")
        self.geometry("1000x680")
        self.minsize(850, 580)

        # --- Apply the shared color/font theme before building any widgets,
        # so every widget created afterward picks up the styled look. ---
        theme.apply_theme(self)

        # --- Database setup, with error handling ---
        # If this fails (e.g. permissions issue, disk full, corrupted file),
        # we show a clear message and exit gracefully instead of crashing
        # with a raw traceback the user won't understand.
        try:
            db.initialize_database()
        except db.DatabaseError as e:
            messagebox.showerror(
                "Startup Error",
                f"Could not initialize the database.\n\n{e}\n\n"
                "The application will now close."
            )
            self.destroy()
            sys.exit(1)

        self._build_header()
        self._build_menu()
        self._build_notebook()

        # Catch any error that happens later, from any button/menu click,
        # that wasn't already handled locally — a final safety net so the
        # app shows a message box instead of silently crashing.
        self.report_callback_exception = self._handle_uncaught_exception

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_header(self):
        """A colored bar across the top with the app name — purely visual,
        but makes the app feel less like a bare default Tkinter window."""
        header = ttk.Frame(self, style="HeaderBar.TFrame")
        header.pack(fill="x", side="top")

        title_label = ttk.Label(
            header, text="🏥  Clinic Health Management System",
            style="Header.TLabel", padding=(15, 12)
        )
        title_label.pack(side="left")

    def _build_menu(self):
        """Build the top menu bar. This gives the app a second, conventional
        way to navigate and act — not just clicking notebook tabs — which is
        what most desktop users expect from a 'real' application.
        """
        menubar = tk.Menu(self)

        # --- File menu ---
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Refresh All Data", command=self._refresh_all)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_exit)
        menubar.add_cascade(label="File", menu=file_menu)

        # --- Patients menu ---
        patients_menu = tk.Menu(menubar, tearoff=0)
        patients_menu.add_command(label="Go to Patients Tab",
                                   command=lambda: self._select_tab(0))
        patients_menu.add_command(label="Add New Patient",
                                   command=lambda: self._focus_form(0, "name_entry"))
        menubar.add_cascade(label="Patients", menu=patients_menu)

        # --- Appointments menu ---
        appointments_menu = tk.Menu(menubar, tearoff=0)
        appointments_menu.add_command(label="Go to Appointments Tab",
                                       command=lambda: self._select_tab(1))
        appointments_menu.add_command(label="Schedule New Appointment",
                                       command=lambda: self._select_tab(1))
        menubar.add_cascade(label="Appointments", menu=appointments_menu)

        # --- Records menu ---
        records_menu = tk.Menu(menubar, tearoff=0)
        records_menu.add_command(label="Go to Medical Records Tab",
                                  command=lambda: self._select_tab(2))
        menubar.add_cascade(label="Records", menu=records_menu)

        # --- Billing menu ---
        billing_menu = tk.Menu(menubar, tearoff=0)
        billing_menu.add_command(label="Go to Billing Tab",
                                  command=lambda: self._select_tab(3))
        billing_menu.add_command(label="Create New Bill",
                                  command=lambda: self._select_tab(3))
        menubar.add_cascade(label="Billing", menu=billing_menu)

        # --- Help menu ---
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self._show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    def _build_notebook(self):
        """Create the tabbed interface and instantiate each module inside it."""
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        # --- Patients tab is created first because the other tabs depend on it
        # (they need its get_patient_choices() helper to populate dropdowns) ---
        self.patients_tab = PatientsTab(self.notebook)
        self.appointments_tab = AppointmentsTab(self.notebook, self.patients_tab)
        self.records_tab = RecordsTab(self.notebook, self.patients_tab)
        self.billing_tab = BillingTab(self.notebook, self.patients_tab)

        self.notebook.add(self.patients_tab, text="  Patients  ")
        self.notebook.add(self.appointments_tab, text="  Appointments  ")
        self.notebook.add(self.records_tab, text="  Medical Records  ")
        self.notebook.add(self.billing_tab, text="  Billing  ")

        # When switching tabs, refresh patient dropdowns/tables so they reflect
        # the latest data (e.g. a patient added moments ago shows up immediately).
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    # ------------------------------------------------------------------
    # Menu actions / navigation helpers
    # ------------------------------------------------------------------

    def _select_tab(self, index):
        """Switch to a tab by index. Used by menu items so the menu bar can
        act as an alternate navigation path alongside clicking tabs directly.
        """
        try:
            self.notebook.select(index)
        except tk.TclError:
            # Defensive: shouldn't happen with a fixed set of tabs, but
            # avoids a crash if the notebook layout ever changes.
            pass

    def _focus_form(self, tab_index, entry_attr_name):
        """Switch to a tab and put the keyboard cursor in a given entry field
        — a small convenience so 'Add New Patient' from the menu actually
        drops the user into the name field, ready to type.
        """
        self._select_tab(tab_index)
        widget = getattr(self.patients_tab, entry_attr_name, None)
        if widget is not None:
            widget.focus_set()

    def _refresh_all(self):
        """Reload every tab's data from the database. Wrapped in a
        try/except because each tab's refresh already handles its own
        errors, but this is a convenient single entry point that should
        never itself raise and crash the app.
        """
        try:
            self.patients_tab.refresh_table()
            self.appointments_tab.refresh_patient_list()
            self.appointments_tab.refresh_table()
            self.records_tab.refresh_patient_list()
            self.billing_tab.refresh_patient_list()
            self.billing_tab.refresh_table()
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Could not refresh data:\n\n{e}")

    def _on_tab_changed(self, event):
        current = self.notebook.nametowidget(self.notebook.select())
        try:
            if current is self.appointments_tab:
                self.appointments_tab.refresh_patient_list()
                self.appointments_tab.refresh_table()
            elif current is self.records_tab:
                self.records_tab.refresh_patient_list()
            elif current is self.billing_tab:
                self.billing_tab.refresh_patient_list()
                self.billing_tab.refresh_table()
            elif current is self.patients_tab:
                self.patients_tab.refresh_table()
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"Could not load tab data:\n\n{e}")

    def _show_about(self):
        messagebox.showinfo(
            "About",
            "Clinic Health Management System\n\n"
            "A learning project built with Python, Tkinter, and SQLite.\n"
            "Modules: Patients, Appointments, Medical Records, Billing."
        )

    def _on_exit(self):
        confirm = messagebox.askyesno("Exit", "Are you sure you want to close the application?")
        if confirm:
            self.destroy()

    # ------------------------------------------------------------------
    # Global safety net
    # ------------------------------------------------------------------

    def _handle_uncaught_exception(self, exc, val, tb):
        """Tkinter calls this automatically whenever an exception escapes
        from inside a button command / event callback and isn't caught
        anywhere else. Without this, Tkinter just prints a traceback to
        the console and the user sees nothing — the app looks like it
        silently did nothing. With this in place, the user always gets
        a message box instead.
        """
        messagebox.showerror(
            "Unexpected Error",
            f"An unexpected error occurred:\n\n{val}\n\n"
            "If this keeps happening, please note what you were doing "
            "and report it."
        )


if __name__ == "__main__":
    app = ClinicApp()
    app.mainloop()
