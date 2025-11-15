# expense_tracker_gui_full.py
# A Tkinter GUI Expense Tracker with charts, CSV storage, recurring support and export.
# Cleaned and fixed for pandas/matplotlib compatibility
import tkinter as tk
from tkinter import messagebox, filedialog
import os
import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from datetime import datetime, date, timedelta
import uuid
import warnings

warnings.simplefilter(action="ignore", category=FutureWarning)

# ---------- Config ----------
DATA_FILE = "expenses.csv"  # CSV where expenses saved
DATE_FORMAT = "%Y-%m-%d"

# ---------- Helper functions ----------
def get_today_date():
    return datetime.now().strftime(DATE_FORMAT)

def should_create_recurring_entry(last_date_str, today_str, frequency):
    """Return True if a recurring entry should be created for 'today' based on last_date and frequency."""
    try:
        last = datetime.strptime(last_date_str, DATE_FORMAT)
        today = datetime.strptime(today_str, DATE_FORMAT)
    except Exception:
        return False

    freq = (frequency or "").lower()
    if freq == "daily":
        return (today - last).days >= 1
    if freq == "weekly":
        return (today - last).days >= 7
    if freq == "monthly":
        # create if month or year differs
        return (today.year != last.year) or (today.month != last.month)
    return False

def ensure_data_file():
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=[
            "id", "date", "category", "amount", "description", "recurring", "frequency"
        ])
        df.to_csv(DATA_FILE, index=False)

def read_data():
    """Read CSV and ensure proper dtypes/columns. Returns empty df if file missing."""
    ensure_data_file()
    df = pd.read_csv(DATA_FILE)
    # Ensure columns exist
    expected = ["id", "date", "category", "amount", "description", "recurring", "frequency"]
    for col in expected:
        if col not in df.columns:
            df[col] = ""
    # Ensure amount numeric
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    # Ensure date column uses consistent string format
    df["date"] = df["date"].astype(str)
    return df[expected]

def write_data(df):
    df.to_csv(DATA_FILE, index=False)

def save_data(df):
    write_data(df)

# ---------- Data operations ----------
def add_expense_to_csv(category, amount, description, recurring, frequency):
    df = read_data()
    new = {
        "id": str(uuid.uuid4()),
        "date": get_today_date(),
        "category": category,
        "amount": float(amount),
        "description": description,
        "recurring": recurring,
        "frequency": frequency
    }
    new_df = pd.DataFrame([new])
    if df.empty:
        df_out = new_df
    else:
        df_out = pd.concat([df, new_df], ignore_index=True, sort=False)
    write_data(df_out)

def export_csv(target_path):
    df = read_data()
    df.to_csv(target_path, index=False)

# ---------- Recurring handling ----------
def apply_recurring_entries():
    df = read_data()
    if df.empty:
        return
    today = get_today_date()
    # Collect new rows (dicts), then concat once
    new_rows = []
    recurring_rows = df[df["recurring"].astype(str).str.lower() == "yes"]
    for _, row in recurring_rows.iterrows():
        last_date = row["date"]
        frequency = row.get("frequency", "Monthly")
        if should_create_recurring_entry(last_date, today, frequency):
            new = {
                "id": str(uuid.uuid4()),
                "date": today,
                "category": row["category"],
                "amount": float(row["amount"]),
                "description": row["description"],
                "recurring": "Yes",
                "frequency": frequency
            }
            new_rows.append(new)

    if new_rows:
        new_df = pd.DataFrame(new_rows)
        df_out = pd.concat([df, new_df], ignore_index=True, sort=False)
        save_data(df_out)

# Apply recurring on startup
ensure_data_file()
apply_recurring_entries()

# ---------- GUI Functions ----------
def save_expense():
    category = category_entry.get().strip()
    amount = amount_entry.get().strip()
    description = description_entry.get().strip()
    recurring = "Yes" if recurring_var.get() else "No"
    frequency = frequency_var.get() if recurring_var.get() else ""

    if category == "" or amount == "":
        messagebox.showerror("Error", "Category and Amount are required!")
        return
    try:
        amount_val = float(amount)
    except ValueError:
        messagebox.showerror("Error", "Amount must be a number!")
        return

    add_expense_to_csv(category, amount_val, description, recurring, frequency)
    messagebox.showinfo("Success", "Expense Added!")
    category_entry.delete(0, tk.END)
    amount_entry.delete(0, tk.END)
    description_entry.delete(0, tk.END)
    recurring_var.set(False)
    frequency_var.set("Monthly")
    refresh_chart()

def view_expenses_window():
    df = read_data()
    if df.empty:
        messagebox.showinfo("Expenses", "No expenses recorded yet.")
        return

    win = tk.Toplevel(window)
    win.title("All Expenses")
    win.geometry("600x500")
    txt = tk.Text(win, wrap="word", font=("Arial", 11))
    txt.pack(fill="both", expand=True, padx=10, pady=10)

    total = 0.0
    for _, row in df.iterrows():
        txt.insert(tk.END, f"Date: {row['date']}\n")
        txt.insert(tk.END, f"Category: {row['category']}\n")
        txt.insert(tk.END, f"Amount: R{row['amount']}\n")
        txt.insert(tk.END, f"Description: {row['description']}\n")
        txt.insert(tk.END, f"Recurring: {row['recurring']} {('('+str(row['frequency'])+')') if str(row['recurring']).lower()=='yes' else ''}\n")
        txt.insert(tk.END, "-"*60 + "\n")
        total += float(row['amount'])
    txt.insert(tk.END, f"\nTotal Spent: R{total}\n")
    txt.config(state="disabled")

def refresh_chart():
    df = read_data()

    # Clear previous chart
    fig.clf()

    # If no data, draw empty canvas and return
    if df.empty:
        canvas.draw()
        return

    # Ensure numeric amounts
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    # Grouping: total per category
    grouped = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    categories = grouped.index.tolist()
    values = grouped.values.tolist()

    ax = fig.add_subplot(111)
    bars = ax.bar(categories, values)
    ax.set_title("Spending by Category")
    ax.set_ylabel("Amount (R)")
    ax.set_xlabel("Category")

    # Rotate and align x labels
    ax.tick_params(axis='x', rotation=45)
    for label in ax.get_xticklabels():
        label.set_horizontalalignment('right')

    # add value labels on bars
    for rect in bars:
        height = rect.get_height()
        ax.annotate(f'R{height:.2f}', xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=9)

    fig.tight_layout()
    canvas.draw()

def export_data_action():
    path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files","*.csv")])
    if not path:
        return
    try:
        export_csv(path)
        messagebox.showinfo("Export", f"Data exported to {path}")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to export: {e}")

# ---------- Build GUI ----------
window = tk.Tk()
window.title("Expense Tracker Pro")
window.geometry("800x520")
window.config(bg="#121212")

# Left frame - form
left = tk.Frame(window, bg="#121212")
left.pack(side="left", fill="y", padx=15, pady=15)

tk.Label(left, text="💸 Expense Tracker Pro", fg="white", bg="#121212", font=("Arial", 16, "bold")).pack(pady=(0,10))

tk.Label(left, text="Category:", fg="white", bg="#121212").pack(anchor="w")
category_entry = tk.Entry(left, font=("Arial", 12), width=30)
category_entry.pack(pady=(0,8))

tk.Label(left, text="Amount (R):", fg="white", bg="#121212").pack(anchor="w")
amount_entry = tk.Entry(left, font=("Arial", 12), width=30)
amount_entry.pack(pady=(0,8))

tk.Label(left, text="Description (optional):", fg="white", bg="#121212").pack(anchor="w")
description_entry = tk.Entry(left, font=("Arial", 12), width=30)
description_entry.pack(pady=(0,8))

# Recurring
recurring_var = tk.BooleanVar(value=False)
rec_frame = tk.Frame(left, bg="#121212")
rec_frame.pack(anchor="w", pady=(8,0))
rec_cb = tk.Checkbutton(rec_frame, text="Recurring (Monthly)", variable=recurring_var, fg="white", bg="#121212", selectcolor="#121212")
rec_cb.pack(side="left")

frequency_var = tk.StringVar(value="Monthly")

# Buttons
tk.Button(left, text="Add Expense", bg="#2ecc71", fg="black", font=("Arial", 11, "bold"), command=save_expense).pack(pady=(12,6), fill="x")
tk.Button(left, text="View All Expenses", bg="#3498db", fg="black", font=("Arial", 11, "bold"), command=view_expenses_window).pack(pady=(0,6), fill="x")
tk.Button(left, text="Export CSV", bg="#f39c12", fg="black", font=("Arial", 11, "bold"), command=export_data_action).pack(pady=(0,6), fill="x")
tk.Button(left, text="Apply Recurring Now", bg="#9b59b6", fg="white", font=("Arial", 10, "bold"),
          command=lambda: (apply_recurring_entries(), refresh_chart(), messagebox.showinfo("Recurring", "Recurring entries applied for this month."))).pack(pady=(6,6), fill="x")
tk.Button(left, text="Exit", bg="#e74c3c", fg="white", font=("Arial", 11, "bold"), command=window.destroy).pack(pady=(6,6), fill="x")

# Right frame - chart
right = tk.Frame(window, bg="#121212")
right.pack(side="right", fill="both", expand=True, padx=10, pady=15)

fig = plt.Figure(figsize=(5,4), dpi=100)
canvas = FigureCanvasTkAgg(fig, master=right)
canvas.get_tk_widget().pack(fill="both", expand=True)

# initial chart draw
refresh_chart()

window.mainloop()
