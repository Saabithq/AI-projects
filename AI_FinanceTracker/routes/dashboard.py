from flask import Blueprint, render_template, session, redirect, url_for
from utils.db import get_db

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    
    # Fetch user data for personalized greeting
    db, cursor = get_db()
    cursor.execute("SELECT email FROM users WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    
    # Current Month Calculations
    import datetime
    today = datetime.date.today()
    start_of_month = today.replace(day=1)
    
    cursor.execute("""
        SELECT type, SUM(amount) as total 
        FROM transactions 
        WHERE user_id = %s AND date >= %s 
        GROUP BY type
    """, (user_id, start_of_month))
    totals = cursor.fetchall()
    
    income = next((t['total'] for t in totals if t['type'] == 'income'), 0) or 0
    expense = next((t['total'] for t in totals if t['type'] == 'expense'), 0) or 0
    balance = income - expense
    
    # AI Prediction
    from utils.ai_prediction import predict_next_month_expense
    predicted_expense = predict_next_month_expense(user_id)
    
    # Category Breakdown for Chart
    cursor.execute("""
        SELECT c.name, SUM(t.amount) as total 
        FROM transactions t 
        JOIN categories c ON t.category_id = c.id 
        WHERE t.user_id = %s AND t.type = 'expense' AND t.date >= %s 
        GROUP BY c.name
    """, (user_id, start_of_month))
    category_data = cursor.fetchall()
    
    category_labels = [row['name'] for row in category_data]
    category_values = [float(row['total']) for row in category_data]
    
    return render_template('dashboard.html', user=user, income=income, expense=expense, balance=balance, prediction=predicted_expense, category_labels=category_labels, category_values=category_values)
