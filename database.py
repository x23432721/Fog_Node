"""
Database Configuration Module
============================

Separate database initialization to avoid circular imports between app.py and models.py
This follows Flask best practices for larger applications.
"""

from flask_sqlalchemy import SQLAlchemy

# Initialize SQLAlchemy instance
db = SQLAlchemy()

def init_db(app):
    """
    Initialize database with Flask app instance.
    
    Args:
        app: Flask application instance
    """
    db.init_app(app)