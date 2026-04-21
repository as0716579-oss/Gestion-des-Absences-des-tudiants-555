import app
from app import app as flask_app
from extensions import db
from models import User, Student, Teacher

def test_registration():
    with flask_app.app_context():
        # Clear existing test data if any
        # User.query.filter_by(email="test@example.com").delete()
        # db.session.commit()
        
        print("Simulating Student Registration...")
        try:
            from flask import request
            # We can't easily mockup request.form directly without a request context
            # but we can call the logic directly
            from werkzeug.security import generate_password_hash
            
            email = "test_student@example.com"
            if User.query.filter_by(email=email).first():
                print("Test user already exists, deleting...")
                User.query.filter_by(email=email).delete()
                db.session.commit()

            new_user = User(
                email=email,
                password_hash=generate_password_hash("password123"),
                role='student',
                status='active'
            )
            db.session.add(new_user)
            db.session.commit()
            print(f"Created User ID: {new_user.id}")

            new_student = Student(
                user_id=new_user.id,
                first_name="Test",
                last_name="Student",
                student_number="G123456789"
            )
            db.session.add(new_student)
            db.session.commit()
            print("Student registration successful.")
            
        except Exception as e:
            import traceback
            print("ERROR DURING REGISTRATION:")
            print(traceback.format_exc())

def test_forgot_password():
    with flask_app.app_context():
        print("\nSimulating Forgot Password...")
        try:
            email = "test_student@example.com"
            user = User.query.filter_by(email=email).first()
            if not user:
                print("User not found for forgot password test.")
                return
            
            import secrets
            token = secrets.token_hex(16)
            user.reset_token = token
            db.session.commit()
            print(f"Forgot password token generated: {token}")
            
        except Exception as e:
            import traceback
            print("ERROR DURING FORGOT PASSWORD:")
            print(traceback.format_exc())

if __name__ == "__main__":
    test_registration()
    test_forgot_password()
