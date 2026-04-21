from app import app
from models import db, User, Teacher, Student, Attendance, Note
from datetime import datetime

with app.app_context():
    # 1. Setup Data
    print("Setting up test data...")
    test_grade = "الأولى إعدادي 1"
    
    # Create Admin
    admin_user = User.query.filter_by(email="admin_test@example.com").first()
    if not admin_user:
        admin_user = User(email="admin_test@example.com", password_hash="hash", role="admin", status="active")
        db.session.add(admin_user)
        db.session.commit()
    
    # Create Teacher
    teacher_user = User.query.filter_by(email="teacher_test@example.com").first()
    if not teacher_user:
        teacher_user = User(email="teacher_test@example.com", password_hash="hash", role="teacher", status="active")
        db.session.add(teacher_user)
        db.session.commit()
        
        teacher = Teacher(user_id=teacher_user.id, first_name="Test", last_name="Teacher", national_id="TCIN123", grade=test_grade)
        db.session.add(teacher)
        db.session.commit()
        
    # Create Student
    student_user = User.query.filter_by(email="student_test@example.com").first()
    if not student_user:
        student_user = User(email="student_test@example.com", password_hash="hash", role="student", status="active")
        db.session.add(student_user)
        db.session.commit()
        
        student = Student(user_id=student_user.id, first_name="Test", last_name="Student", student_number="SMASSAR", national_id="SCIN", grade=test_grade)
        db.session.add(student)
        db.session.commit()

    # Create other grade student
    other_student_user = User.query.filter_by(email="other_student@example.com").first()
    if not other_student_user:
        other_student_user = User(email="other_student@example.com", password_hash="hash", role="student", status="active")
        db.session.add(other_student_user)
        db.session.commit()
        
        other_student = Student(user_id=other_student_user.id, first_name="Other", last_name="Student", student_number="OMASSAR", national_id="OCIN", grade="الأولى إعدادي 2")
        db.session.add(other_student)
        db.session.commit()

    # Add Absences
    print("Adding absences...")
    for _ in range(3):
        att = Attendance(student_id=student_user.id, teacher_id=teacher_user.id, date=datetime.now().date(), period="Morning", present=False)
        db.session.add(att)
    db.session.commit()
    
    # Add Notes
    print("Adding notes...")
    for i in range(2):
        note = Note(student_id=student_user.id, teacher_id=teacher_user.id, content=f"Test note {i}")
        db.session.add(note)
    db.session.commit()

    print("\nExecuting Search Logic...")
    query = "Test" # Matches both students' first names
    assigned_grade = Teacher.query.filter_by(user_id=teacher_user.id).first().grade
    
    # Filter Logic
    students = Student.query.filter(
        Student.grade == assigned_grade,
        ((Student.first_name.like(f'%{query}%')) | 
         (Student.last_name.like(f'%{query}%')) | 
         (Student.student_number.like(f'%{query}%')))
    ).all()
    
    print(f"Found {len(students)} students in the assigned grade matching '{query}'.")
    
    for s in students:
        total_absences = Attendance.query.filter_by(student_id=s.user_id, present=False).count()
        recent_notes = Note.query.filter_by(student_id=s.user_id).order_by(Note.created_at.desc()).limit(3).all()
        
        print(f"Student: {s.first_name} {s.last_name}")
        print(f"Total Absences: {total_absences}")
        print(f"Recent Notes ({len(recent_notes)}):")
        for n in recent_notes:
            print(f"  - {n.content}")

    print("\nCleanup...")
    # Clean up test data
    db.session.query(Attendance).filter_by(teacher_id=teacher_user.id).delete()
    db.session.query(Note).filter_by(teacher_id=teacher_user.id).delete()
    db.session.delete(Student.query.filter_by(user_id=student_user.id).first())
    db.session.delete(Student.query.filter_by(user_id=other_student_user.id).first())
    db.session.delete(Teacher.query.filter_by(user_id=teacher_user.id).first())
    db.session.delete(student_user)
    db.session.delete(other_student_user)
    db.session.delete(teacher_user)
    db.session.commit()
    print("Done.")
