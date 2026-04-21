import os
from app import app
from models import db, User, Teacher, Student, Grade, GradeObjection
import json

app.config['TESTING'] = True
app.config['WTF_CSRF_ENABLED'] = False
client = app.test_client()

def run_tests():
    with app.app_context():
        # Clean up existing test objection
        existing = GradeObjection.query.filter_by(student_id=19).first()
        if existing:
            db.session.delete(existing)
            db.session.commit()
            
        student_user = User.query.get(19)
        teacher_user = User.query.get(18)
        
        if not student_user or not teacher_user:
            print("Test data missing. Please ensure student ID 19 and teacher ID 18 exist.")
            return
            
        # 1. Test student submitting an objection
        print("\n--- Testing Objection Submission ---")
        with client.session_transaction() as sess:
            sess['_user_id'] = str(student_user.id)
            
        data = {
            'teacher_id': teacher_user.id,
            'exam_field': 'exam1',
            'reason': 'Test objection reason'
        }
        import sys
        
        resp = client.post('/student/submit_objection', json=data)
        resp_json = resp.get_json()
        print(f"Status: {resp.status_code}")
        print(f"Response: {json.dumps(resp_json, ensure_ascii=False).encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)}")
        
        # 2. Test duplicate objection prevention
        print("\n--- Testing Duplicate Prevention ---")
        duplicate_resp = client.post('/student/submit_objection', json=data)
        dup_json = duplicate_resp.get_json()
        print(f"Status: {duplicate_resp.status_code}")
        print(f"Response: {json.dumps(dup_json, ensure_ascii=False).encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)}")
        
        # 3. Test teacher resolving the objection
        print("\n--- Testing Objection Resolution ---")
        client.post('/login', data={'user_identifier': teacher_user.id, 'password': teacher_user.id, 'role': 'teacher'}, follow_redirects=True)
            
        objection = GradeObjection.query.filter_by(student_id=student_user.id, teacher_id=teacher_user.id, exam_field='exam1', status='pending').first()
        
        if not objection:
            print("Error: Could not find the pending objection.")
            return
            
        resolve_data = {
            'objection_id': objection.id,
            'status': 'resolved'
        }
        
        resolve_resp = client.post('/teacher/resolve_objection', json=resolve_data)
        print(f"Resolve Status: {resolve_resp.status_code}")
        print(f"Resolve Response: {resolve_resp.get_json()}")
        
        # Verify status update in DB
        db.session.refresh(objection)
        print(f"Final DB Status: {objection.status}")
        
        # Cleanup
        db.session.delete(objection)
        db.session.commit()
        print("\nTests completed successfully.")

if __name__ == '__main__':
    run_tests()
