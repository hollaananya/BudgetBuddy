# 💰 BudgetBuddy — Personal Finance Manager (Flask + SQLite + Chart.js)

BudgetBuddy is a simple yet powerful **personal finance tracker** built with Flask, SQLite, and Chart.js.  
It helps you **manage income, expenses, and loans**, while providing clear analytics through interactive charts.

## 🚀 Quickstart (Local)

```bash
# create & activate virtual environment
python3 -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows

# install dependencies
pip install -r requirements.txt

# set a secret key (required)
export SECRET_KEY="change-me"    # macOS/Linux
set SECRET_KEY="change-me"       # Windows (cmd)

# run the app
python app.py
# open in browser: http://127.0.0.1:5000

```

## Project Structure
```
BudgetBuddy/
 ├─ app.py            # Main Flask app + routes
 ├─ config.py         # Configuration (SECRET_KEY, DB path)
 ├─ database.py       # SQLAlchemy setup + init
 ├─ models.py         # ORM models: Transaction, Loan
 ├─ requirements.txt  # Python dependencies
 ├─ templates/        # HTML templates (Jinja2 + Bootstrap)
 │   ├─ base.html
 │   ├─ dashboard.html
 │   ├─ loans.html
 │   └─ transactions.html
 └─ static/           # Static files
     └─ style.css
```

## Features

- **Transactions**: add/edit/delete income and expenses, custom categories, notes, and dates
- **Analytics**:
  - Doughnut chart: **expense by category**
  - Line chart: **monthly income vs expense**
- **Loans**:
  - Add loans with principal, interest rate (% per year), tenure (months), start date
  - Auto compute **monthly EMI**
  - **Add EMI as expense** with one click

