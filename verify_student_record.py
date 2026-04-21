from app import app
from models import db, User, Teacher, Student

with app.app_context():
    # Find the test student we created earlier
    student = Student.query.filter_by(first_name="Test", last_name="Student").first()
    teacher_user = User.query.filter_by(email="teacher_test@example.com").first()
    
    if student and teacher_user:
        print(f"Testing access for student ID {student.user_id} as teacher {teacher_user.id}")
        
        with app.test_client() as client:
            # Login as the test teacher
            client.post('/login', data={'email': 'teacher_test@example.com', 'password': 'hash', 'role': 'teacher'})
            
            # Request the student record
            response = client.get(f'/teacher/student_record/{student.user_id}')
            
            print(f"Status Code: {response.status_code}")
            html_content = response.data.decode('utf-8')
            
            # Verify expected elements are in the HTML
            if "سجل التلميذ" in html_content:
                print("SUCCESS: Page title found.")
            if "مجموع الغياب" in html_content:
                print("SUCCESS: Absences section found.")
            if "دفتر الملاحظات" in html_content:
                print("SUCCESS: Notes section found.")
            
            # Check the other student (not in teacher's class)
            other_student = Student.query.filter_by(first_name="Other", last_name="Student").first()
            if other_student:
                print(f"\nTesting access control for student ID {other_student.user_id} (outside class)")
                response2 = client.get(f'/teacher/student_record/{other_student.user_id}', follow_redirects=True)
                html_content2 = response2.data.decode('utf-8')
                if "لا تملك صلاحية الوصول" in html_content2:
                    print("SUCCESS: Access control blocked correctly.")
                else:
                    print("FAILURE: Access control failed to block.")
    else:
        print("Test data not found.")
