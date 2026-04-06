import mysql.connector
from flask import current_app, g
from config import Config

def get_db():
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        g.cursor = g.db.cursor(dictionary=True)
    return g.db, g.cursor

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    try:
        # Connect without database selected to create it if it doesn't exist
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DB}")
        print(f"Database {Config.MYSQL_DB} checked/created.")
        conn.close()

        # Connect to the database and run schema
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB
        )
        cursor = conn.cursor()
        
        with open('schema.sql', 'r') as f:
            schema = f.read()
            # Split commands by semicolon to execute them one by one
            commands = schema.split(';')
            for command in commands:
                if command.strip():
                    try:
                        cursor.execute(command)
                    except mysql.connector.Error as err:
                        print(f"Error executing command: {err}")
                        
        conn.commit()
        print("Database schema initialized.")
        conn.close()
    except mysql.connector.Error as err:
        print(f"Error initializing database: {err}")

def init_app(app):
    app.teardown_appcontext(close_db)
