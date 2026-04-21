from app import app
from extensions import db
from models import User
from werkzeug.security import generate_password_hash

def create_admin():
    with app.app_context():
        admin_email = "admin@lycee.com"
        existing_admin = User.query.filter_by(email=admin_email, role='admin').first()
        
        if not existing_admin:
            admin = User(
                email=admin_email,
                password_hash=generate_password_hash("admin123"),
                role='admin',
                status='active'
            )
            db.session.add(admin)
            db.session.commit()
            print(f"Admin user created: {admin_email} / admin123")
        else:
            print(f"Admin user already exists: {admin_email}")

if __name__ == "__main__":
    create_admin()
