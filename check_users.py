from app import app, db
from models import User, Student, Teacher

with app.app_context():
    users = User.query.all()
    print(f"Total users: {len(users)}")
    for u in users:
        print(f"User ID: {u.id}, Email: {u.email}, Role: {u.role}, Status: {u.status}")
        if u.role == 'student':
            s = Student.query.filter_by(user_id=u.id).first()
            if s:
                print(f"  Student -> Massar: {s.student_number}, CIN: {s.national_id}")
        elif u.role == 'teacher':
            t = Teacher.query.filter_by(user_id=u.id).first()
            if t:
                print(f"  Teacher -> CIN: {t.national_id}")
