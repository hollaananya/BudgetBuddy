from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime, date
from sqlalchemy import func, case
from database import SessionLocal, init_db
from models import Transaction, Loan

def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")
    init_db()

    CATEGORIES = [
        "Food","Rent","Utilities","Transport","Shopping","Health","Education",
        "Entertainment","Loan EMI","Savings","Other"
    ]

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        SessionLocal.remove()

    @app.route("/")
    def dashboard():
        db = SessionLocal()
        # Totals
        income_total = db.query(func.coalesce(func.sum(
            case((Transaction.ttype=="Income", Transaction.amount), else_=0.0)
        ), 0.0)).scalar()
        expense_total = db.query(func.coalesce(func.sum(
            case((Transaction.ttype=="Expense", Transaction.amount), else_=0.0)
        ), 0.0)).scalar()
        balance = (income_total or 0) - (expense_total or 0)

        # Category breakdown (expenses only)
        cat_rows = db.query(Transaction.category, func.sum(Transaction.amount))            .filter(Transaction.ttype=="Expense")            .group_by(Transaction.category).all()
        cat_labels = [r[0] for r in cat_rows]
        cat_values = [round(r[1], 2) for r in cat_rows]

        # Monthly trend
        monthly_rows = db.query(
            func.strftime('%Y-%m', Transaction.tdate).label('ym'),
            func.sum(case((Transaction.ttype=="Income", Transaction.amount), else_=0.0)).label('income'),
            func.sum(case((Transaction.ttype=="Expense", Transaction.amount), else_=0.0)).label('expense')
        ).group_by('ym').order_by('ym').all()
        months = [r[0] for r in monthly_rows]
        monthly_income = [float(r[1] or 0) for r in monthly_rows]
        monthly_expense = [float(r[2] or 0) for r in monthly_rows]

        # Loans
        loans = db.query(Loan).all()
        loans_data = [l.to_dict() for l in loans]

        # Recent transactions
        recent = db.query(Transaction).order_by(Transaction.tdate.desc()).limit(10).all()

        db.close()
        return render_template(
            "dashboard.html",
            income_total=round(income_total or 0, 2),
            expense_total=round(expense_total or 0, 2),
            balance=round(balance, 2),
            cat_labels=cat_labels,
            cat_values=cat_values,
            months=months,
            monthly_income=monthly_income,
            monthly_expense=monthly_expense,
            loans=loans_data,
            recent=recent
        )

    # ---------------- Transactions ----------------
    @app.route("/transactions")
    def transactions():
        db = SessionLocal()
        q = db.query(Transaction)
        ttype = request.args.get("type")  # Income/Expense
        category = request.args.get("category")
        start = request.args.get("start")
        end = request.args.get("end")

        if ttype in {"Income","Expense"}:
            q = q.filter(Transaction.ttype == ttype)
        if category:
            q = q.filter(Transaction.category == category)
        if start:
            try:
                sd = datetime.fromisoformat(start).date()
                q = q.filter(Transaction.tdate >= sd)
            except Exception:
                pass
        if end:
            try:
                ed = datetime.fromisoformat(end).date()
                q = q.filter(Transaction.tdate <= ed)
            except Exception:
                pass

        rows = q.order_by(Transaction.tdate.desc()).all()
        db.close()
        return render_template("transactions.html", rows=rows)

    @app.route("/transactions/add", methods=["GET","POST"])
    def add_transaction():
        if request.method == "POST":
            ttype = request.form.get("type")
            category = request.form.get("category") or "Other"
            # Custom category field overrides dropdown if provided
            custom_category = request.form.get("custom_category")
            if custom_category:
                category = custom_category.strip()[:50]
            amount = request.form.get("amount")
            tdate = request.form.get("date")
            note = request.form.get("note","").strip()[:255]

            errors = []
            if ttype not in {"Income","Expense"}:
                errors.append("Type must be Income or Expense.")
            try:
                amount = float(amount)
                if amount <= 0:
                    errors.append("Amount must be positive.")
            except Exception:
                errors.append("Amount must be a valid number.")
            try:
                tdate_obj = datetime.fromisoformat(tdate).date()
            except Exception:
                errors.append("Date must be valid (YYYY-MM-DD).")

            if errors:
                for e in errors: flash(e, "danger")
                return render_template("transaction_form.html", CATEGORIES=CATEGORIES, form=request.form)

            db = SessionLocal()
            tx = Transaction(ttype=ttype, category=category, amount=amount, tdate=tdate_obj, note=note)
            db.add(tx)
            db.commit()
            db.close()
            flash("Transaction added.", "success")
            return redirect(url_for("transactions"))

        return render_template("transaction_form.html", CATEGORIES=CATEGORIES, form={})

    @app.route("/transactions/<int:tx_id>/edit", methods=["GET","POST"])
    def edit_transaction(tx_id):
        db = SessionLocal()
        tx = db.query(Transaction).get(tx_id)
        if not tx:
            db.close()
            flash("Transaction not found.", "danger")
            return redirect(url_for("transactions"))

        if request.method == "POST":
            ttype = request.form.get("type")
            category = request.form.get("category") or "Other"
            custom_category = request.form.get("custom_category")
            if custom_category:
                category = custom_category.strip()[:50]
            amount = request.form.get("amount")
            tdate = request.form.get("date")
            note = request.form.get("note","").strip()[:255]

            errors = []
            if ttype not in {"Income","Expense"}:
                errors.append("Type must be Income or Expense.")
            try:
                amount = float(amount)
                if amount <= 0:
                    errors.append("Amount must be positive.")
            except Exception:
                errors.append("Amount must be a valid number.")
            try:
                tdate_obj = datetime.fromisoformat(tdate).date()
            except Exception:
                errors.append("Date must be valid (YYYY-MM-DD).")

            if errors:
                for e in errors: flash(e, "danger")
                db.close()
                return render_template("transaction_form.html", CATEGORIES=CATEGORIES, form=request.form, edit=True, tx_id=tx_id)

            tx.ttype = ttype
            tx.category = category
            tx.amount = amount
            tx.tdate = tdate_obj
            tx.note = note
            db.commit()
            db.close()
            flash("Transaction updated.", "success")
            return redirect(url_for("transactions"))

        form = {
            "type": tx.ttype,
            "category": tx.category,
            "amount": tx.amount,
            "date": tx.tdate.isoformat(),
            "note": tx.note
        }
        db.close()
        return render_template("transaction_form.html", CATEGORIES=CATEGORIES, form=form, edit=True, tx_id=tx_id)

    @app.post("/transactions/<int:tx_id>/delete")
    def delete_transaction(tx_id):
        db = SessionLocal()
        tx = db.query(Transaction).get(tx_id)
        if not tx:
            db.close()
            flash("Transaction not found.", "danger")
            return redirect(url_for("transactions"))
        db.delete(tx)
        db.commit()
        db.close()
        flash("Transaction deleted.", "success")
        return redirect(url_for("transactions"))

    # ---------------- Loans ----------------
    @app.route("/loans", methods=["GET","POST"])
    def loans():
        db = SessionLocal()
        if request.method == "POST":
            name = (request.form.get("name") or "Loan").strip()[:100]
            principal = request.form.get("principal")
            interest_rate = request.form.get("interest_rate")
            tenure_months = request.form.get("tenure_months")
            start_date = request.form.get("start_date")

            errors = []
            try:
                principal = float(principal)
                if principal <= 0: errors.append("Principal must be positive.")
            except Exception:
                errors.append("Principal must be a valid number.")
            try:
                interest_rate = float(interest_rate)
                if interest_rate < 0: errors.append("Interest rate cannot be negative.")
            except Exception:
                errors.append("Interest rate must be a valid number.")
            try:
                tenure_months = int(float(tenure_months))
                if tenure_months <= 0: errors.append("Tenure (months) must be positive.")
            except Exception:
                errors.append("Tenure (months) must be an integer.")
            try:
                sd = datetime.fromisoformat(start_date).date()
            except Exception:
                errors.append("Start date must be valid (YYYY-MM-DD).")

            if errors:
                for e in errors: flash(e, "danger")
            else:
                loan = Loan(name=name, principal=principal, interest_rate=interest_rate,
                            tenure_months=tenure_months, start_date=sd)
                db.add(loan)
                db.commit()
                flash("Loan added.", "success")

        loans = db.query(Loan).all()
        db.close()
        return render_template("loans.html", loans=loans)

    @app.post("/loans/<int:loan_id>/delete")
    def delete_loan(loan_id):
        db = SessionLocal()
        loan = db.query(Loan).get(loan_id)
        if loan:
            db.delete(loan)
            db.commit()
            flash("Loan deleted.", "success")
        db.close()
        return redirect(url_for("loans"))

    @app.post("/loans/<int:loan_id>/pay_emi")
    def pay_emi(loan_id):
        db = SessionLocal()
        loan = db.query(Loan).get(loan_id)
        if not loan:
            db.close()
            flash("Loan not found.", "danger")
            return redirect(url_for("loans"))
        emi_amount = loan.monthly_emi()
        tx = Transaction(
            ttype="Expense",
            category="Loan EMI",
            amount=emi_amount,
            tdate=date.today(),
            note=f"EMI payment for {loan.name}"
        )
        db.add(tx)
        db.commit()
        db.close()
        flash(f"EMI of ₹{emi_amount} added as expense.", "success")
        return redirect(url_for("transactions"))

    # ---------- Simple JSON APIs (optional use) ----------
    @app.get("/api/summary")
    def api_summary():
        db = SessionLocal()
        income = db.query(func.coalesce(func.sum(
            case((Transaction.ttype=="Income", Transaction.amount), else_=0.0)
        ), 0.0)).scalar() or 0.0
        expense = db.query(func.coalesce(func.sum(
            case((Transaction.ttype=="Expense", Transaction.amount), else_=0.0)
        ), 0.0)).scalar() or 0.0
        db.close()
        return jsonify({"income": round(income,2), "expense": round(expense,2), "balance": round(income-expense,2)})

    return app

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5001))  # default to 5001
    app = create_app()
    app.run(host="0.0.0.0", port=port, debug=True)

