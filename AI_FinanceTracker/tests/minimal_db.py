import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

try:
    conn = mysql.connector.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        user=os.getenv('MYSQL_USER', 'root'),
        password=os.getenv('MYSQL_PASSWORD', ''),
        database=os.getenv('MYSQL_DB', 'financial_app')
    )
    cursor = conn.cursor()
    print("Connected successfully.")
    
    # Try creating a user
    email = 'minimal_test@example.com'
    
    # Cleanup first
    cursor.execute("DELETE FROM users WHERE email = %s", (email,))
    conn.commit()
    print("Cleanup done.")
    
    cursor.execute("INSERT INTO users (email) VALUES (%s)", (email,))
    conn.commit()
    print(f"User inserted with ID: {cursor.lastrowid}")
    
    # Cleanup after
    cursor.execute("DELETE FROM users WHERE email = %s", (email,))
    conn.commit()
    print("Cleanup done.")
    
    conn.close()

except mysql.connector.Error as err:
    print(f"Error: {err}")
except Exception as e:
    print(f"General Error: {e}")
