from flask import Blueprint, request, render_template, redirect, url_for, flash, session
from utils.db import get_db
from utils.email_service import generate_otp, send_otp_email
import bcrypt
import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        
        # Check if email is valid (basic check)
        if not email or '@' not in email:
            flash('Invalid email address.', 'danger')
            return redirect(url_for('auth.login'))

        # Generate OTP
        otp = generate_otp()
        otp_hash = bcrypt.hashpw(otp.encode('utf-8'), bcrypt.gensalt())
        
        expires_at = datetime.datetime.now() + datetime.timedelta(minutes=5)
        
        db, cursor = get_db()
        
        # Invalidate previous OTPs for this email
        cursor.execute("UPDATE otp_sessions SET is_used = TRUE WHERE email = %s", (email,))
        
        # Store new OTP
        cursor.execute(
            "INSERT INTO otp_sessions (email, otp_hash, expires_at) VALUES (%s, %s, %s)",
            (email, otp_hash, expires_at)
        )
        db.commit()
        
        # Send Email
        if send_otp_email(email, otp):
            session['pending_email'] = email
            flash('OTP sent to your email.', 'success')
            return redirect(url_for('auth.verify_otp'))
        else:
            flash('Failed to send OTP. Please try again.', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    email = session.get('pending_email')
    if not email:
        return redirect(url_for('auth.login'))
        
    if request.method == 'POST':
        otp_input = request.form['otp']
        
        db, cursor = get_db()
        cursor.execute(
            "SELECT * FROM otp_sessions WHERE email = %s AND is_used = FALSE AND expires_at > NOW() ORDER BY created_at DESC LIMIT 1",
            (email,)
        )
        otp_record = cursor.fetchone()
        
        if otp_record:
            if otp_record['attempts'] >= 3:
                flash('Too many failed attempts. Request a new OTP.', 'danger')
                return redirect(url_for('auth.login'))
            
            if bcrypt.checkpw(otp_input.encode('utf-8'), otp_record['otp_hash'].encode('utf-8')):
                # OTP Verified
                cursor.execute("UPDATE otp_sessions SET is_used = TRUE WHERE id = %s", (otp_record['id'],))
                
                # Check if user exists, if not create
                cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
                user = cursor.fetchone()
                
                if not user:
                    cursor.execute("INSERT INTO users (email) VALUES (%s)", (email,))
                    db.commit()
                    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
                    user = cursor.fetchone()
                else:
                    db.commit()

                # Create Session
                session.clear()
                session['user_id'] = user['id']
                session['email'] = user['email']
                
                flash('Logged in successfully.', 'success')
                return redirect(url_for('dashboard.index'))
            else:
                # Increment attempts
                cursor.execute("UPDATE otp_sessions SET attempts = attempts + 1 WHERE id = %s", (otp_record['id'],))
                db.commit()
                flash('Invalid OTP.', 'danger')
        else:
            flash('OTP expired or invalid.', 'danger')
            
    return render_template('verify_otp.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
