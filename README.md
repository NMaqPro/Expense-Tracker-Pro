Expense Tracker GUI

A simple, fast, and clean Python Tkinter Expense Tracking App with data stored in Excel and grouped summaries.

Features:

Add expenses with:

Description

Category

Amount

Date

Automatically saves to expenses.xlsx

View expenses in a clean Tkinter table

Group expenses by category or date

Export-ready data

Comes with a standalone EXE (no Python needed)

Screenshots
Main Window

Add Expense

Expense Table

View Expenses

Technologies Used

Python 3

Tkinter

Pandas

Matplotlib

OpenPyXL

PyInstaller (for EXE build)

Running the Program (Python Version)

Install dependencies:

pip install pandas matplotlib openpyxl pillow


Run:

python expense_tracker_gui.py

Windows EXE

Download the compiled EXE inside the dist folder:

dist/expense_tracker_gui.exe

🏗️ Build EXE Yourself
pyinstaller --onefile --windowed expense_tracker_gui.py

Contact

Created by Nkosinathi Maqutyana
For feedback or improvements, feel free to open an issue or pull request.