import unittest
from unittest.mock import patch, MagicMock
import sys
import os
import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app

class TestRoutesMock(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()
        self.user_id = 1
        self.category_id = 5

    def login(self, mock_session):
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user_id
            sess['email'] = 'test@example.com'

    @patch('routes.budgets.get_db')
    def test_set_category_budget(self, mock_get_db):
        # Mock DB
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_get_db.return_value = (mock_conn, mock_cursor)
        
        # Scenario: Budget does not exist, insert new
        # "SELECT id FROM budgets..." -> None
        mock_cursor.fetchone.return_value = None 
        
        self.login(None)
        
        response = self.client.post('/budgets/set', data={
            'amount': '150.00',
            'category_id': str(self.category_id)
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 302)
        # self.assertIn(b'Budget updated successfully', response.data) # Flash message is in session, hard to check without following
        
        # Verify SQL execution
        # We expect an INSERT into budgets with category_id
        # get_db is called, cursor is used.
        # Check calls to cursor.execute
        # First call is SELECT check
        # Second call is INSERT
        
        # We can inspect the SQL query strings in calls
        calls = mock_cursor.execute.call_args_list
        insert_call = calls[-1] # Should be the insert
        sql = insert_call[0][0]
        params = insert_call[0][1]
        
        self.assertIn('INSERT INTO budgets', sql)
        self.assertIn('category_id', sql)
        self.assertEqual(params[1], '150.00') # amount
        self.assertEqual(params[3], str(self.category_id)) # category_id

    @patch('routes.transactions.get_db')
    @patch('routes.transactions.send_alert_email')
    def test_transaction_exceeds_category_budget(self, mock_send_email, mock_get_db):
        # Mock DB
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_get_db.return_value = (mock_conn, mock_cursor)
        
        self.login(None)
        
        # We need to orchestrate the fetchone/fetchall returns for the transaction flow
        # 1. INSERT transaction -> execute
        # 2. SELECT budgets (category specific) -> fetchone returns budget
        # 3. SELECT SUM(transactions) -> fetchone returns total
        # 4. SELECT email -> fetchone returns user email
        
        # Setup side_effect for fetchone
        # Note: The order depends exactly on the code path
        
        budget_limit = 100.0
        spent_so_far = 150.0 # Exceeds 100
        
        mock_cursor.fetchone.side_effect = [
            {'amount': budget_limit, 'name': 'Food'}, # 2. Category Budget found
            {'total': spent_so_far},                  # 3. Total expenses > limit
            {'email': 'test@example.com'},            # 4. User email
            None, # Overall budget catch (we can ignore or make it None)
        ]
        
        response = self.client.post('/transactions/add', data={
            'amount': '20.00',
            'category_id': str(self.category_id),
            'description': 'Lunch',
            'date': datetime.date.today().strftime('%Y-%m-%d'),
            'type': 'expense'
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 302)
        
        # Verify email was sent
        mock_send_email.assert_called_once()
        args = mock_send_email.call_args[0]
        self.assertEqual(args[0], 'test@example.com')
        self.assertIn('exceeded your Food budget', args[1])
        self.assertIn('150.0', args[1])

    @patch('routes.budgets.get_db')
    def test_contribute_goal(self, mock_get_db):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_get_db.return_value = (mock_conn, mock_cursor)
        
        self.login(None)
        
        # Mock finding the goal
        current_amount = 100.0
        contribution = 50.0
        goal_id = 10
        
        mock_cursor.fetchone.return_value = {'current_amount': current_amount}
        
        response = self.client.post('/budgets/goals/contribute', data={
            'goal_id': str(goal_id),
            'amount': str(contribution)
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 302)
        
        # Verify Update
        # Expect UPDATE goals SET current_amount = 150.0 ...
        calls = mock_cursor.execute.call_args_list
        update_call = calls[-1]
        sql = update_call[0][0]
        params = update_call[0][1]
        
        self.assertIn('UPDATE goals', sql)
        self.assertEqual(params[0], 150.0) # New amount
        self.assertEqual(params[1], str(goal_id))

if __name__ == '__main__':
    # Use TextTestRunner to force output to stdout buffer
    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2)
    unittest.main(testRunner=runner, exit=False)
