from app import app, db
from models import GradeObjection, Grade

with app.app_context():
    objections = GradeObjection.query.all()
    print(f"Total objections: {len(objections)}")
    for obj in objections:
        print(f"Objection ID: {obj.id}, Teacher ID: {obj.teacher_id}, Exam Field: {obj.exam_field}, Created At Type: {type(obj.created_at)}, Status: {obj.status}")
        grade = Grade.query.filter_by(student_id=obj.student_id, teacher_id=obj.teacher_id).first()
        if grade:
            val = getattr(grade, obj.exam_field, None)
            print(f"  Current Grade Type: {type(val)} Value: {val}")
