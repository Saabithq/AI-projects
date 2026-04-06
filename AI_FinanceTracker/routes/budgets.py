from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.db import get_db
import datetime

budgets_bp = Blueprint('budgets', __name__, url_prefix='/budgets')

@budgets_bp.route('/', methods=['GET'])
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    db, cursor = get_db()
    
    # Get current month
    today = datetime.date.today()
    current_month = today.replace(day=1)
    
    # Fetch global budget
    cursor.execute("""
        SELECT * FROM budgets 
        WHERE user_id = %s AND month = %s AND category_id IS NULL
    """, (user_id, current_month))
    overall_budget = cursor.fetchone()
    
    # Calculate global expenses
    cursor.execute("""
        SELECT SUM(amount) as total 
        FROM transactions 
        WHERE user_id = %s AND type = 'expense' AND date >= %s
    """, (user_id, current_month))
    result = cursor.fetchone()
    total_expense = result['total'] if result and result['total'] else 0

    # Fetch Category Budgets
    cursor.execute("""
        SELECT b.*, c.name as category_name
        FROM budgets b
        JOIN categories c ON b.category_id = c.id
        WHERE b.user_id = %s AND b.month = %s
    """, (user_id, current_month))
    category_budgets = cursor.fetchall()
    
    # Calculate expenses per category budget
    category_budgets_data = []
    for budget in category_budgets:
        cursor.execute("""
            SELECT SUM(amount) as total 
            FROM transactions 
            WHERE user_id = %s AND category_id = %s AND date >= %s
        """, (user_id, budget['category_id'], current_month))
        res = cursor.fetchone()
        spent = res['total'] if res and res['total'] else 0
        
        category_budgets_data.append({
            'budget': budget,
            'spent': spent,
            'percent': min(100, (float(spent) / float(budget['amount'])) * 100) if budget['amount'] > 0 else 0
        })
    
    # Fetch Categories for dropdown
    cursor.execute("SELECT * FROM categories WHERE user_id = %s OR user_id IS NULL", (user_id,))
    categories = cursor.fetchall()
    
    # Fetch Goals
    cursor.execute("SELECT * FROM goals WHERE user_id = %s", (user_id,))
    goals = cursor.fetchall()
    
    return render_template('budgets.html', 
                           overall_budget=overall_budget, 
                           total_expense=total_expense, 
                           category_budgets_data=category_budgets_data,
                           categories=categories,
                           current_month=current_month.strftime('%B %Y'), 
                           goals=goals)

@budgets_bp.route('/set', methods=['POST'])
def set_budget():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    amount = request.form['amount']
    # If category_id is provided and not empty, use it. Otherwise None/NULL.
    category_id = request.form.get('category_id')
    if not category_id:
        category_id = None
    
    # Get current month
    today = datetime.date.today()
    current_month = today.replace(day=1)
    
    db, cursor = get_db()
    
    try:
        # Check if budget exists
        query = "SELECT id FROM budgets WHERE user_id = %s AND month = %s"
        params = [user_id, current_month]
        
        if category_id:
            query += " AND category_id = %s"
            params.append(category_id)
        else:
            query += " AND category_id IS NULL"
            
        cursor.execute(query, tuple(params))
        existing_budget = cursor.fetchone()
        
        if existing_budget:
            cursor.execute("UPDATE budgets SET amount = %s WHERE id = %s", (amount, existing_budget['id']))
        else:
            cursor.execute("""
                INSERT INTO budgets (user_id, amount, month, category_id) 
                VALUES (%s, %s, %s, %s)
            """, (user_id, amount, current_month, category_id))
            
        db.commit()
        flash('Budget updated successfully.', 'success')
    except Exception as e:
        db.rollback()
        flash(f'Error updating budget: {str(e)}', 'danger')
    
    return redirect(url_for('budgets.index'))

@budgets_bp.route('/goals/add', methods=['POST'])
def add_goal():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    name = request.form['name']
    target = request.form['target_amount']
    deadline = request.form['deadline'] if request.form['deadline'] else None
    
    db, cursor = get_db()
    try:
        cursor.execute("""
            INSERT INTO goals (user_id, name, target_amount, deadline) 
            VALUES (%s, %s, %s, %s)
        """, (user_id, name, target, deadline))
        db.commit()
        flash('Savings goal added.', 'success')
    except Exception as e:
        db.rollback()
        flash(f'Error adding goal: {str(e)}', 'danger')

    return redirect(url_for('budgets.index'))

@budgets_bp.route('/goals/contribute', methods=['POST'])
def contribute_goal():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    goal_id = request.form['goal_id']
    amount = float(request.form['amount'])
    
    db, cursor = get_db()
    try:
        # Verify goal belongs to user
        cursor.execute("SELECT current_amount FROM goals WHERE id = %s AND user_id = %s", (goal_id, user_id))
        goal = cursor.fetchone()
        
        if goal:
            new_amount = float(goal['current_amount']) + amount
            cursor.execute("UPDATE goals SET current_amount = %s WHERE id = %s", (new_amount, goal_id))
            db.commit()
            flash(f'Added ${amount} to your goal!', 'success')
        else:
            flash('Goal not found.', 'danger')
    except Exception as e:
        db.rollback()
        flash(f'Error updating goal: {str(e)}', 'danger')
        
    return redirect(url_for('budgets.index'))

@budgets_bp.route('/goals/delete/<int:id>', methods=['POST'])
def delete_goal(id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    db, cursor = get_db()
    
    try:
        cursor.execute("DELETE FROM goals WHERE id = %s AND user_id = %s", (id, user_id))
        db.commit()
        flash('Goal deleted.', 'info')
    except Exception as e:
        db.rollback()
        flash(f'Error deleting goal: {str(e)}', 'danger')
        
    return redirect(url_for('budgets.index'))
