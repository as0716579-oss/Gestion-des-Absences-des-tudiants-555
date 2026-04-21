from extensions import db
from flask_login import UserMixin
from datetime import datetime

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False) # admin, teacher, student
    status = db.Column(db.String(20), default='pending') # pending, active, rejected
    verification_token = db.Column(db.String(100))
    reset_token = db.Column(db.String(100))
    reset_expires = db.Column(db.DateTime)
    recovery_email = db.Column(db.String(120)) # Manually recorded email for password recovery
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Teacher(db.Model):
    __tablename__ = 'teachers'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    national_id = db.Column(db.String(20), unique=True)
    subject = db.Column(db.String(100))
    department = db.Column(db.String(100))
    grade = db.Column(db.String(50)) # Assigned class section
    user = db.relationship('User', backref=db.backref('teacher', uselist=False))

class Student(db.Model):
    __tablename__ = 'students'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    student_number = db.Column(db.String(20), unique=True) # Masar number
    national_id = db.Column(db.String(20)) # CIN for password initialization
    grade = db.Column(db.String(50))
    section = db.Column(db.String(50))
    user = db.relationship('User', backref=db.backref('student', uselist=False))

class Announcement(db.Model):
    __tablename__ = 'announcements'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20)) # admin, teacher
    target_audience = db.Column(db.String(20)) # all, teachers, students
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    period = db.Column(db.Integer, nullable=False)
    present = db.Column(db.Boolean, default=True)

class Note(db.Model):
    __tablename__ = 'notes'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Grade(db.Model):
    __tablename__ = 'grades'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=True)
    semester = db.Column(db.Integer, default=1)  # 1 = الدورة الأولى, 2 = الدورة الثانية
    exam1 = db.Column(db.Float)
    exam2 = db.Column(db.Float)
    exam3 = db.Column(db.Float)
    exam4 = db.Column(db.Float)
    activities = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
class GradeObjection(db.Model):
    __tablename__ = 'grade_objections'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exam_field = db.Column(db.String(50), nullable=False) # e.g. exam1, activities
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending') # pending, resolved, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DisciplinaryReport(db.Model):
    __tablename__ = 'disciplinary_reports'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category = db.Column(db.String(50), nullable=False) # سلوكية, دراسية, تنظيمية, أخلاقية, خطيرة
    reason = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DocumentRequest(db.Model):
    __tablename__ = 'document_requests'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    document_type = db.Column(db.String(100), nullable=False) 
    status = db.Column(db.String(20), default='pending') # pending, completed, rejected
    response_type = db.Column(db.String(20)) # generated, uploaded
    generated_content = db.Column(db.Text)
    file_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TeacherAbsence(db.Model):
    __tablename__ = 'teacher_absences'
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(100), nullable=False) 
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Schedule(db.Model):
    __tablename__ = 'schedules'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False) # e.g., "الاولى اعدادي 2" or "أحمد محمود"
    type = db.Column(db.String(20), nullable=False) # 'class' or 'teacher'
    file_path = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  # اسم المادة
    level = db.Column(db.String(50), nullable=False)   # الأولى إعدادي / الثانية إعدادي / الثالثة إعدادي
    coefficient = db.Column(db.Integer, nullable=False, default=1)  # المعامل
    regional_coefficient = db.Column(db.Integer, nullable=True)  # معامل الجهوي (الثالثة فقط)

