from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.db import get_db
import datetime

transactions_bp = Blueprint('transactions', __name__, url_prefix='/transactions')

@transactions_bp.route('/', methods=['GET'])
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    
    db, cursor = get_db()
    
    # Fetch transactions
    cursor.execute("""
        SELECT t.*, c.name as category_name 
        FROM transactions t 
        LEFT JOIN categories c ON t.category_id = c.id 
        WHERE t.user_id = %s 
        ORDER BY t.date DESC
    """, (user_id,))
    transactions = cursor.fetchall()
    
    # Fetch categories for the add form
    cursor.execute("SELECT * FROM categories WHERE user_id = %s OR user_id IS NULL", (user_id,))
    categories = cursor.fetchall()
    
    return render_template('transactions.html', transactions=transactions, categories=categories)

@transactions_bp.route('/add', methods=['POST'])
def add():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    amount = request.form['amount']
    category_id = request.form['category_id']
    description = request.form['description']
    date = request.form['date']
    type = request.form['type']
    
    db, cursor = get_db()
    try:
        cursor.execute("""
            INSERT INTO transactions (user_id, category_id, amount, description, date, type)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (user_id, category_id, amount, description, date, type))
        db.commit()
        
        # Check for Budget Exceeded Alert
        if type == 'expense':
            from utils.email_service import send_alert_email
            
            # Get start of the month for the transaction date
            trans_date = datetime.datetime.strptime(date, '%Y-%m-%d').date()
            start_of_month = trans_date.replace(day=1)
            
            # Check Category Specific Budget FIRST
            cursor.execute("""
                SELECT amount, c.name 
                FROM budgets b
                JOIN categories c ON b.category_id = c.id
                WHERE b.user_id = %s AND b.month = %s AND b.category_id = %s
            """, (user_id, start_of_month, category_id))
            cat_budget = cursor.fetchone()
            
            if cat_budget:
                cursor.execute("""
                    SELECT SUM(amount) as total 
                    FROM transactions 
                    WHERE user_id = %s AND category_id = %s AND date >= %s AND date < %s
                """, (user_id, category_id, start_of_month, (start_of_month + datetime.timedelta(days=32)).replace(day=1)))
                result = cursor.fetchone()
                cat_total = result['total'] if result and result['total'] else 0
                
                if float(cat_total) > float(cat_budget['amount']):
                    # Fetch user email
                    cursor.execute("SELECT email FROM users WHERE id = %s", (user_id,))
                    user = cursor.fetchone()
                    
                    send_alert_email(
                        user['email'], 
                        f"Warning: You have exceeded your {cat_budget['name']} budget of ${cat_budget['amount']}. Current total: ${cat_total}."
                    )
                    flash(f'Warning: {cat_budget["name"]} budget exceeded!', 'warning')

            # Check Overall Budget (Existing logic)
            cursor.execute("""
                SELECT amount FROM budgets 
                WHERE user_id = %s AND month = %s AND category_id IS NULL
            """, (user_id, start_of_month))
            budget = cursor.fetchone()
            
            if budget:
                # Calculate total expense
                cursor.execute("""
                    SELECT SUM(amount) as total 
                    FROM transactions 
                    WHERE user_id = %s AND type = 'expense' AND date >= %s AND date < %s
                """, (user_id, start_of_month, (start_of_month + datetime.timedelta(days=32)).replace(day=1)))
                result = cursor.fetchone()
                total_expense = result['total'] if result and result['total'] else 0
                
                if float(total_expense) > float(budget['amount']):
                    # Fetch user email if we haven't already
                    if 'user' not in locals():
                        cursor.execute("SELECT email FROM users WHERE id = %s", (user_id,))
                        user = cursor.fetchone()
                    
                    send_alert_email(
                        user['email'], 
                        f"Warning: You have exceeded your monthly overall budget of ${budget['amount']}. Current total: ${total_expense}."
                    )
                    flash('Warning: Overall budget exceeded!', 'warning')
        
        flash('Transaction added successfully.', 'success')

    except Exception as e:
        db.rollback()
        flash(f'Error adding transaction: {str(e)}', 'danger')

    return redirect(url_for('transactions.index'))

@transactions_bp.route('/delete/<int:id>', methods=['POST'])
def delete(id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    db, cursor = get_db()
    
    # Ensure the transaction belongs to the user
    cursor.execute("DELETE FROM transactions WHERE id = %s AND user_id = %s", (id, user_id))
    db.commit()
    
    flash('Transaction deleted.', 'info')
    return redirect(url_for('transactions.index'))
