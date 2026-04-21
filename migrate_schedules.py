from app import app, db
from models import Schedule

with app.app_context():
    print("Creating schedules table...")
    Schedule.__table__.create(db.engine, checkfirst=True)
    print("Table created successfully.")
