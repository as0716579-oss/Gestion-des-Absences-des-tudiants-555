from app import app, db
from models import DisciplinaryReport

def migrate():
    with app.app_context():
        # Create specifically the new table without dropping others
        DisciplinaryReport.__table__.create(db.engine, checkfirst=True)
        print("Migrated DisciplinaryReport table successfully.")

if __name__ == "__main__":
    migrate()
