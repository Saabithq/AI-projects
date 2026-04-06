from flask import Flask, render_template
from config import Config
from utils.db import init_app

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize Database
    init_app(app)

    # Register Blueprints
    from routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from routes.dashboard import dashboard_bp
    app.register_blueprint(dashboard_bp)

    from routes.transactions import transactions_bp
    app.register_blueprint(transactions_bp)
    
    from routes.budgets import budgets_bp
    app.register_blueprint(budgets_bp)
    
    from routes.categories import categories_bp
    app.register_blueprint(categories_bp)

    @app.route('/')
    def index():
        return redirect(url_for('dashboard.index'))

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
