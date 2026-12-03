import os
from flask_sqlalchemy import SQLAlchemy

current_dir = os.path.abspath(os.path.dirname(__file__))
db_path = 'sqlite:///' + os.path.join(current_dir, 'portal.db')

db = SQLAlchemy()


class Exam(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    deadline = db.Column(db.String(50), nullable=False)
    exam_date = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    official_link = db.Column(db.String(300), nullable=True)


class Scholarship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False, default='Government')
    reward = db.Column(db.String(100), nullable=False)
    eligibility = db.Column(db.String(250), nullable=False)
    deadline = db.Column(db.String(50), nullable=False)
    official_link = db.Column(db.String(300), nullable=True)