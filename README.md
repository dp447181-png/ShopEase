# ShopEase - Python Shop Management System

A desktop GUI project made with Python Tkinter and SQLite.

## Features
- Dashboard with product, stock, bill and sales totals
- Add/update and delete products
- Inventory and low-stock indicator
- Customer details and phone number
- Shopping cart and automatic total calculation
- Complete sale and automatic stock deduction
- Bill history with view/print-style receipt window
- Save customer bill as a TXT file
- Customer directory with visits and total spend
- Sales reports (all-time, today's sales, average bill, daily summary)
- SQLite database saves data between app launches

## Requirements
- Python 3.9 or later
- Tkinter (included with most standard Python desktop installations)
- SQLite (included with Python)

No pip packages are required.

## Run
1. Extract `ShopEase_Python_Project.zip`.
2. Open a terminal or command prompt in the extracted folder.
3. Run:

   `python app.py`

On Windows, `py app.py` may also work.

The database `shopease.db` is created automatically in the same folder.

## Notes
- This is a desktop Python/Tkinter project, not an Android app or a web-hosted application.
- Online Python compilers often do not support Tkinter windows. Run it on a computer with Python and Tkinter installed.
- The receipt can be saved as a text file. For a real shop, add tax rules, backups, user login and a proper printer integration as needed.
