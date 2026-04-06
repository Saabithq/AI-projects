import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import Config
import random
import string

def generate_otp(length=6):
    """Generate a numeric OTP of given length."""
    return ''.join(random.choices(string.digits, k=length))

def send_email(to_email, subject, body):
    """Send an email using the configured SMTP server."""
    try:
        msg = MIMEMultipart()
        msg['From'] = Config.MAIL_DEFAULT_SENDER or Config.MAIL_USERNAME
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
        server.starttls() if Config.MAIL_USE_TLS else None
        server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
        text = msg.as_string()
        server.sendmail(Config.MAIL_USERNAME, to_email, text)
        server.quit()
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

def send_otp_email(to_email, otp):
    """Send OTP verification email."""
    subject = "Your Login OTP - Financial App"
    body = f"Your OTP for login is: {otp}\n\nThis OTP is valid for 5 minutes."
    return send_email(to_email, subject, body)

def send_alert_email(to_email, alert_message):
    """Send budget alert email."""
    subject = "Budget Alert - Financial App"
    body = f"Alert: {alert_message}"
    return send_email(to_email, subject, body)
