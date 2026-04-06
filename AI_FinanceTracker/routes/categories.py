from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.db import get_db

categories_bp = Blueprint('categories', __name__, url_prefix='/categories')

@categories_bp.route('/', methods=['GET'])
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    db, cursor = get_db()
    
    # Fetch categories (global + user specific)
    cursor.execute("""
        SELECT * FROM categories 
        WHERE user_id = %s OR user_id IS NULL
        ORDER BY type, name
    """, (user_id,))
    categories = cursor.fetchall()
    
    return render_template('categories.html', categories=categories)

@categories_bp.route('/add', methods=['POST'])
def add():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    name = request.form['name']
    type = request.form['type']
    
    db, cursor = get_db()
    
    # Check if category already exists for user
    cursor.execute("""
        SELECT id FROM categories 
        WHERE (user_id = %s OR user_id IS NULL) AND name = %s AND type = %s
    """, (user_id, name, type))
    
    if cursor.fetchone():
        flash('Category already exists.', 'warning')
    else:
        cursor.execute("""
            INSERT INTO categories (user_id, name, type) 
            VALUES (%s, %s, %s)
        """, (user_id, name, type))
        db.commit()
        flash('Category added successfully.', 'success')
        
    return redirect(url_for('categories.index'))

@categories_bp.route('/delete/<int:id>', methods=['POST'])
def delete(id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    db, cursor = get_db()
    
    # Only allow deleting user-defined categories
    cursor.execute("DELETE FROM categories WHERE id = %s AND user_id = %s", (id, user_id))
    
    if cursor.rowcount > 0:
        db.commit()
        flash('Category deleted.', 'info')
    else:
        flash('Cannot delete this category.', 'danger')
        
    return redirect(url_for('categories.index'))
