import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from utils.db import get_db
import datetime

def predict_next_month_expense(user_id):
    db, cursor = get_db()
    
    # Fetch historical expense data
    cursor.execute("""
        SELECT date, amount 
        FROM transactions 
        WHERE user_id = %s AND type = 'expense'
        ORDER BY date ASC
    """, (user_id,))
    data = cursor.fetchall()
    
    if not data:
        return 0.0
    
    # Convert to DataFrame
    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    df['month_year'] = df['date'].dt.to_period('M')
    
    # Group by month
    monthly_expenses = df.groupby('month_year')['amount'].sum().reset_index()
    monthly_expenses['month_ordinal'] = monthly_expenses['month_year'].apply(lambda x: x.ordinal)
    
    # Check if we have enough data (at least 2 months)
    if len(monthly_expenses) < 2:
        # Simple average or last month if not enough data
        return float(monthly_expenses['amount'].mean())
    
    # Prepare data for Linear Regression
    X = monthly_expenses[['month_ordinal']]
    y = monthly_expenses['amount']
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict for next month
    last_month_ordinal = monthly_expenses['month_ordinal'].max()
    next_month_ordinal = np.array([[last_month_ordinal + 1]])
    
    prediction = model.predict(next_month_ordinal)[0]
    
    # Ensure non-negative prediction
    return max(0.0, float(prediction))
