import sys
import os
import unittest
import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from utils.db import get_db, init_db

class TestRoutes(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False # Disable CSRF for testing
        self.client = self.app.test_client()
        
        with self.app.app_context():
            get_db.teardown(None) # Reset DB connection if any
            init_db()
            db, cursor = get_db()
            
            # Cleanup potential leftovers
            cursor.execute("DELETE FROM users WHERE email = 'test@example.com'")
            db.commit()

            # Create a test user
            cursor.execute("INSERT INTO users (email) VALUES ('test@example.com')")
            db.commit()
            self.user_id = cursor.lastrowid
            
            # Create a category
            cursor.execute("INSERT INTO categories (user_id, name, type) VALUES (%s, 'TestFood', 'expense')", (self.user_id,))
            db.commit()
            self.category_id = cursor.lastrowid

    def tearDown(self):
        with self.app.app_context():
            db, cursor = get_db()
            cursor.execute("DELETE FROM users WHERE id = %s", (self.user_id,))
            db.commit()

    def login(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user_id
            sess['email'] = 'test@example.com'

    def test_category_budget(self):
        self.login()
        
        # 1. Set Category Budget
        print("\nTesting Category Budget...")
        response = self.client.post('/budgets/set', data={
            'amount': 100,
            'category_id': self.category_id
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Budget updated successfully', response.data)
        
        # Verify in DB
        with self.app.app_context():
            db, cursor = get_db()
            cursor.execute("SELECT amount FROM budgets WHERE user_id = %s AND category_id = %s", (self.user_id, self.category_id))
            budget = cursor.fetchone()
            print(f"Set Budget: {budget['amount']}")
            self.assertEqual(float(budget['amount']), 100.0)

        # 2. Add Transaction within budget
        print("Adding Transaction (Within Budget)...")
        response = self.client.post('/transactions/add', data={
            'amount': 50,
            'category_id': self.category_id,
            'description': 'Lunch',
            'date': datetime.date.today().strftime('%Y-%m-%d'),
            'type': 'expense'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'budget exceeded', response.data)

        # 3. Add Transaction exceeding budget
        print("Adding Transaction (Exceeding Budget)...")
        response = self.client.post('/transactions/add', data={
            'amount': 60, # Total 110 > 100
            'category_id': self.category_id,
            'description': 'Dinner',
            'date': datetime.date.today().strftime('%Y-%m-%d'),
            'type': 'expense'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Check for flash message warning
        # Note: The flash message might be in the html response
        self.assertIn(b'budget exceeded', response.data)
        print("Expected warning found in response.")

    def test_goal_contribution(self):
        self.login()
        
        # 1. Add Goal
        print("\nTesting Goal Contribution...")
        response = self.client.post('/budgets/goals/add', data={
            'name': 'New Car',
            'target_amount': 5000,
            'deadline': ''
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Get Goal ID
        with self.app.app_context():
            db, cursor = get_db()
            cursor.execute("SELECT id, current_amount FROM goals WHERE user_id = %s AND name = 'New Car'", (self.user_id,))
            goal = cursor.fetchone()
            goal_id = goal['id']
            print(f"Goal Created. Current Amount: {goal['current_amount']}")
            self.assertEqual(float(goal['current_amount']), 0.0)

        # 2. Contribute to Goal
        response = self.client.post('/budgets/goals/contribute', data={
            'goal_id': goal_id,
            'amount': 500
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Added $500.0 to your goal', response.data)

        # Verify in DB
        with self.app.app_context():
            db, cursor = get_db()
            cursor.execute("SELECT current_amount FROM goals WHERE id = %s", (goal_id,))
            goal = cursor.fetchone()
            print(f"Goal Updated. Current Amount: {goal['current_amount']}")
            self.assertEqual(float(goal['current_amount']), 500.0)

if __name__ == '__main__':
    unittest.main()
