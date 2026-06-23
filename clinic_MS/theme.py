"""
theme.py
---------
Centralized color palette, fonts, and ttk style configuration.

Calling apply_theme(root) once, right after creating the main Tk window,
configures every ttk widget style used across all tabs — so individual
tab files don't need to repeat styling code.
"""

from tkinter import ttk

# ----------------------------------------------------------------------
# Color palette
# ----------------------------------------------------------------------
COLOR_PRIMARY = "#1B5E78"        # deep teal — header bars, primary buttons
COLOR_PRIMARY_DARK = "#123C4D"   # darker teal — hover/active states
COLOR_ACCENT = "#2E9E8C"         # soft teal-green — secondary buttons/highlights
COLOR_DANGER = "#C0392B"         # muted red — delete/cancel actions
COLOR_WARNING = "#D68910"        # amber — warnings, unpaid status
COLOR_SUCCESS = "#1E8449"        # green — paid/completed status
COLOR_BG = "#F4F7F8"             # light background for the whole app
COLOR_PANEL_BG = "#FFFFFF"       # white background for forms/panels
COLOR_TEXT = "#1C2B30"           # near-black text
COLOR_MUTED_TEXT = "#5B6B70"     # grey-ish text for secondary labels
COLOR_TABLE_HEADER_BG = "#1B5E78"
COLOR_TABLE_HEADER_FG = "#FFFFFF"
COLOR_TABLE_ROW_ALT = "#EAF1F2"  # subtle stripe for alternating rows

# ----------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------
FONT_FAMILY = "Segoe UI"          # falls back gracefully on most systems
FONT_NORMAL = (FONT_FAMILY, 10)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_HEADING = (FONT_FAMILY, 14, "bold")
FONT_SUBHEADING = (FONT_FAMILY, 11, "bold")
FONT_SMALL = (FONT_FAMILY, 9)
FONT_BUTTON = (FONT_FAMILY, 10, "bold")


def apply_theme(root):
    """Configure ttk styles and root window background. Call once at startup."""
    root.configure(bg=COLOR_BG)

    style = ttk.Style(root)
    # 'clam' theme is the most reliably customizable built-in ttk theme
    # across platforms (colors render correctly on Windows/Linux/Mac).
    try:
        style.theme_use("clam")
    except Exception:
        pass  # if 'clam' isn't available, fall back to whatever default exists

    # --- General widget defaults ---
    style.configure(".", font=FONT_NORMAL, background=COLOR_BG, foreground=COLOR_TEXT)

    # --- Frames / LabelFrames ---
    style.configure("TFrame", background=COLOR_BG)
    style.configure("TLabelframe", background=COLOR_BG, foreground=COLOR_TEXT,
                     font=FONT_SUBHEADING, borderwidth=1, relief="solid")
    style.configure("TLabelframe.Label", background=COLOR_BG, foreground=COLOR_PRIMARY,
                     font=FONT_SUBHEADING)

    # --- Labels ---
    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_NORMAL)

    # A special style for the app header bar title
    style.configure("Header.TLabel", background=COLOR_PRIMARY, foreground="white",
                     font=FONT_HEADING)
    style.configure("HeaderBar.TFrame", background=COLOR_PRIMARY)

    # Style for the small summary banners (e.g. billing totals)
    style.configure("Summary.TLabel", background=COLOR_BG, foreground=COLOR_PRIMARY_DARK,
                     font=FONT_SUBHEADING)
    style.configure("Muted.TLabel", background=COLOR_BG, foreground=COLOR_MUTED_TEXT,
                     font=FONT_SMALL)
    style.configure("ErrorMuted.TLabel", background=COLOR_BG, foreground=COLOR_DANGER,
                     font=FONT_SMALL)

    # --- Buttons ---
    style.configure("TButton", font=FONT_BUTTON, padding=6,
                     background=COLOR_ACCENT, foreground="white", borderwidth=0)
    style.map("TButton",
              background=[("active", COLOR_PRIMARY_DARK), ("disabled", "#B6C2C4")],
              foreground=[("disabled", "#7C8A8D")])

    style.configure("Primary.TButton", background=COLOR_PRIMARY, foreground="white")
    style.map("Primary.TButton", background=[("active", COLOR_PRIMARY_DARK)])

    style.configure("Danger.TButton", background=COLOR_DANGER, foreground="white")
    style.map("Danger.TButton", background=[("active", "#922B21")])

    style.configure("Success.TButton", background=COLOR_SUCCESS, foreground="white")
    style.map("Success.TButton", background=[("active", "#145A32")])

    # --- Entries / Comboboxes ---
    style.configure("TEntry", padding=4, font=FONT_NORMAL, fieldbackground=COLOR_PANEL_BG)
    style.configure("TCombobox", padding=4, font=FONT_NORMAL, fieldbackground=COLOR_PANEL_BG)

    # --- Notebook (tab bar) ---
    style.configure("TNotebook", background=COLOR_BG, borderwidth=0, tabmargins=(2, 5, 2, 0))
    style.configure("TNotebook.Tab", font=FONT_BOLD, padding=(16, 8),
                     background="#D6E4E6", foreground=COLOR_TEXT)
    style.map("TNotebook.Tab",
              background=[("selected", COLOR_PRIMARY)],
              foreground=[("selected", "white")])

    # --- Treeview (tables) ---
    style.configure("Treeview", font=FONT_NORMAL, rowheight=26,
                     background=COLOR_PANEL_BG, fieldbackground=COLOR_PANEL_BG,
                     foreground=COLOR_TEXT, borderwidth=0)
    style.configure("Treeview.Heading", font=FONT_BOLD,
                     background=COLOR_TABLE_HEADER_BG, foreground=COLOR_TABLE_HEADER_FG,
                     relief="flat")
    style.map("Treeview.Heading", background=[("active", COLOR_PRIMARY_DARK)])
    style.map("Treeview", background=[("selected", COLOR_ACCENT)],
              foreground=[("selected", "white")])

    # --- Scrollbar ---
    style.configure("Vertical.TScrollbar", background=COLOR_ACCENT, troughcolor=COLOR_BG,
                     borderwidth=0, arrowsize=12)

    return style


def style_tree_row_tags(tree):
    """Apply alternating row-stripe colors to a Treeview.
    Call this once after creating the tree; then call apply_row_stripes()
    every time the tree is refreshed/repopulated.
    """
    tree.tag_configure("oddrow", background=COLOR_PANEL_BG)
    tree.tag_configure("evenrow", background=COLOR_TABLE_ROW_ALT)


def apply_row_stripes(tree):
    """Re-tag all current rows in a Treeview so alternating colors stay
    correct after inserts/deletes. Call right after repopulating a table.
    """
    for index, row_id in enumerate(tree.get_children("")):
        tag = "evenrow" if index % 2 == 0 else "oddrow"
        tree.item(row_id, tags=(tag,))
