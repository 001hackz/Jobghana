from flask_sqlalchemy import SQLAlchemy
try:
    from flask_login import UserMixin
except Exception:
    # Avoid hard dependency on flask_login for simple deployments
    UserMixin = object
from datetime import datetime

# Centralized DB and models used by the app
# Keep models minimal so migrations are straightforward

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(300), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='job_seeker')  # 'job_seeker' or 'employer'
    is_employer = db.Column(db.Boolean, default=False)
    jobs = db.relationship('Job', backref='author', lazy=True)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text, nullable=True)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # author (employer)
