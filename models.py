from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import math
from datetime import date

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    ttype = Column(String(20), nullable=False)   # 'Income' or 'Expense'
    category = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    tdate = Column(Date, nullable=False)
    note = Column(String(255), default="")

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.ttype,
            "category": self.category,
            "amount": self.amount,
            "date": self.tdate.isoformat(),
            "note": self.note or ""
        }

class Loan(Base):
    __tablename__ = "loans"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    principal = Column(Float, nullable=False)
    interest_rate = Column(Float, nullable=False)  # Annual %
    tenure_months = Column(Integer, nullable=False)
    start_date = Column(Date, nullable=False)

    def monthly_emi(self):
        # EMI formula: P * r * (1+r)^n / ((1+r)^n - 1)
        # r = monthly interest rate (annual/12/100)
        P = self.principal
        r = self.interest_rate / 12.0 / 100.0
        n = self.tenure_months
        if r == 0:
            return round(P / n, 2) if n > 0 else 0.0
        emi = P * r * (1 + r)**n / ((1 + r)**n - 1)
        return round(emi, 2)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "principal": self.principal,
            "interest_rate": self.interest_rate,
            "tenure_months": self.tenure_months,
            "start_date": self.start_date.isoformat(),
            "emi": self.monthly_emi()
        }
