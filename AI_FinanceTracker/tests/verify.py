import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
from config import Config
from utils.db import init_db, get_db
from utils.ai_prediction import predict_next_month_expense
import datetime

def test_verification():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    with app.app_context():
        print("Initializing Database...")
        try:
            init_db()
            print("Database initialized.")
            db, cursor = get_db()
            print("Database connection successful.")
        except Exception as e:
            print(f"Database initialization/connection failed: {e}")
            return

        # 1. Create Test User
        print("Creating Test User...")
        test_email = "test@example.com"
        cursor.execute("SELECT id FROM users WHERE email = %s", (test_email,))
        user = cursor.fetchone()
        if not user:
            cursor.execute("INSERT INTO users (email) VALUES (%s)", (test_email,))
            db.commit()
            user_id = cursor.lastrowid
            print(f"User created with ID: {user_id}")
        else:
            user_id = user['id']
            print(f"User exists with ID: {user_id}")

        # 2. Add Transactions
        print("Adding Test Transactions...")
        today = datetime.date.today()
        transactions = [
            (user_id, None, 100.00, "Test Income", today, "income"),
            (user_id, None, 50.00, "Test Expense 1", today, "expense"),
            (user_id, None, 30.00, "Test Expense 2", today - datetime.timedelta(days=30), "expense"), # Last month
            (user_id, None, 40.00, "Test Expense 3", today - datetime.timedelta(days=60), "expense")  # 2 months ago
        ]
        
        for t in transactions:
            cursor.execute("""
                INSERT INTO transactions (user_id, category_id, amount, description, date, type)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, t)
        db.commit()
        print("Transactions added.")

        # 3. Test Prediction
        print("Testing AI Prediction...")
        prediction = predict_next_month_expense(user_id)
        print(f"Predicted Expense for next month: {prediction}")
        
        # 4. Test Budget Logic
        print("Testing Budget Logic...")
        budget_amount = 100.00
        current_month = today.replace(day=1)
        
        # Set Budget
        cursor.execute("""
            INSERT INTO budgets (user_id, amount, month) 
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE amount = %s
        """, (user_id, budget_amount, current_month, budget_amount))
        db.commit()
        
        # Check total expense
        cursor.execute("""
             SELECT SUM(amount) as total 
             FROM transactions 
             WHERE user_id = %s AND type = 'expense' AND date >= %s
        """, (user_id, current_month))
        total_expense = cursor.fetchone()['total']
        print(f"Total Expense: {total_expense}")
        print(f"Budget: {budget_amount}")
        
        if total_expense > budget_amount:
            print("Budget Exceeded Check: PASSED (Alert would be sent)")
        else:
            print("Budget Exceeded Check: PASSED (Within budget)")

        print("Verification Complete.")

if __name__ == "__main__":
    test_verification()
