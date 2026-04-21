from app import app
from models import db, User, Teacher, Student, Grade

with app.app_context():
    # Setup test data
    test_grade = "الأولى إعدادي 1"
    
    teacher_user = User.query.filter_by(email="teacher_grades@example.com").first()
    if not teacher_user:
        teacher_user = User(email="teacher_grades@example.com", password_hash="hash", role="teacher", status="active")
        db.session.add(teacher_user)
        db.session.commit()
        teacher = Teacher(user_id=teacher_user.id, first_name="T", last_name="Grades", national_id="TG123", grade=test_grade)
        db.session.add(teacher)
        db.session.commit()
    
    student_user = User.query.filter_by(email="student_grades@example.com").first()
    if not student_user:
        student_user = User(email="student_grades@example.com", password_hash="hash", role="student", status="active")
        db.session.add(student_user)
        db.session.commit()
        student = Student(user_id=student_user.id, first_name="S", last_name="Grades", student_number="SG123", national_id="SCIN", grade=test_grade)
        db.session.add(student)
        db.session.commit()
    else:
        student = Student.query.filter_by(user_id=student_user.id).first()

    print(f"Testing grades for student ID {student.user_id} as teacher {teacher_user.id}")
    
    with app.test_client() as client:
        # Login test user
        client.post('/login', data={'email': 'teacher_grades@example.com', 'password': 'hash', 'role': 'teacher'})
        
        # Test GET
        response = client.get('/teacher/manage_grades')
        if "إدارة النقط" in response.data.decode('utf-8'):
            print("SUCCESS: Manage Grades page rendered.")
            
        # Test POST
        save_resp = client.post('/teacher/save_grades', json={'student_id': student.user_id, 'exam1': 14.5, 'activities': 18})
        print(f"Save Status: {save_resp.status_code}")
        print(f"Save Data: {save_resp.data.decode('utf-8')}")

        
        grade = Grade.query.filter_by(student_id=student.user_id, teacher_id=teacher_user.id).first()
        if grade and grade.exam1 == 14.5 and grade.activities == 18.0:
            print("SUCCESS: Grades saved correctly to the database.")
            
        # Test clear
        client.post('/teacher/save_grades', json={'student_id': student.user_id, 'exam1': ''})
        grade_cleared = Grade.query.filter_by(student_id=student.user_id, teacher_id=teacher_user.id).first()
        if grade_cleared and grade_cleared.exam1 is None:
            print("SUCCESS: Empty string clears grade to NULL.")

    # Cleanup
    db.session.query(Grade).filter_by(teacher_id=teacher_user.id).delete()
    db.session.delete(Student.query.filter_by(user_id=student_user.id).first())
    db.session.delete(Teacher.query.filter_by(user_id=teacher_user.id).first())
    db.session.delete(student_user)
    db.session.delete(teacher_user)
    db.session.commit()
    print("Cleanup done.")

