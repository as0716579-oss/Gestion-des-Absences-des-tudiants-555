import os
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db, login_manager

from markupsafe import Markup

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-123')

@app.template_filter('nl2br')
def nl2br_filter(s):
    if not s:
        return ""
    return Markup(s.replace('\n', '<br>\n'))

# Database configuration and connection test
db_url = os.getenv('DATABASE_URL')
db_host = os.getenv('DB_HOST', '127.0.0.1')
db_port = os.getenv('DB_PORT', '3306')
db_user = os.getenv('DB_USER', 'root')
db_pass = os.getenv('DB_PASS', '')
db_name = os.getenv('DB_NAME', 'lycee_imam_malik')

use_sqlite = False

if not db_url:
    # Test MySQL connection
    try:
        import pymysql
        print(f"Testing MySQL connection to {db_host}:{db_port}...")
        conn = pymysql.connect(
            host=db_host,
            user=db_user,
            password=db_pass,
            port=int(db_port),
            connect_timeout=2
        )
        conn.close()
        app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
        print("MySQL connection test successful.")
    except Exception as e:
        print(f"MySQL connection failed: {e}")
        if os.getenv('FLASK_ENV') == 'development' or db_host in ['127.0.0.1', 'localhost']:
            print("Falling back to local SQLite...")
            app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///local_test.db'
            use_sqlite = True
        else:
            # In production, we must have a real DB
            app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# SMTP Configuration
app.config['MAIL_SERVER'] = os.getenv('SMTP_HOST', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('SMTP_PORT', 587))
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('SMTP_USER', 'as0716579@gmail.com')
app.config['MAIL_PASSWORD'] = os.getenv('SMTP_PASS', '')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('SMTP_USER', 'as0716579@gmail.com')

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'auth.unified_login'

# Ensure tables exist
with app.app_context():
    try:
        import models
        db.create_all()
        if use_sqlite:
            print("Running on SQLite: local_test.db")
        else:
            print("Database tables verified.")
    except Exception as e:
        print(f"Database error during table creation: {e}")

# Register blueprints
from routes.auth import auth as auth_blueprint
from routes.teacher import teacher as teacher_blueprint
from routes.student import student as student_blueprint
from routes.admin import admin as admin_blueprint

app.register_blueprint(auth_blueprint)
app.register_blueprint(teacher_blueprint, url_prefix='/teacher')
app.register_blueprint(student_blueprint, url_prefix='/student')
app.register_blueprint(admin_blueprint, url_prefix='/admin')

from models import User

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    from models import Announcement
    announcements = Announcement.query.filter_by(target_audience='all').order_by(Announcement.created_at.desc()).limit(6).all()
    return render_template('index.html', announcements=announcements)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('عذراً، هذه المنطقة مخصصة للإدارة فقط.')
        return redirect(url_for('index'))
    from models import Student, Teacher, Announcement, User
    stats = {
        'total_students': Student.query.count(),
        'total_teachers': Teacher.query.count(),
        'active_announcements': Announcement.query.filter_by(target_audience='all').count(),
        'pending_approvals': User.query.filter_by(status='pending').count()
    }
    return render_template('admin_dashboard.html', stats=stats)

@app.route('/teacher/dashboard')
@login_required
def teacher_dashboard():
    if current_user.role != 'teacher':
        return redirect(url_for('index'))
    from models import Student, Attendance, DisciplinaryReport, Teacher, Schedule
    from datetime import datetime
    
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    stats = {
        'total_students': Student.query.count(),
        'today_attendance': Attendance.query.filter_by(date=datetime.utcnow().date()).count(),
        'reports_count': DisciplinaryReport.query.filter_by(teacher_id=current_user.id).count()
    }
    
    # Fetch Personal Teacher Schedule
    personal_schedule = None
    class_schedules = []
    
    if teacher:
        full_name = f"{teacher.first_name} {teacher.last_name}"
        personal_schedule = Schedule.query.filter_by(type='teacher', title=full_name).order_by(Schedule.uploaded_at.desc()).first()
        
        # Fetch Class Schedules for the classes this teacher teaches
        if teacher.grade:
            assigned_grades = [g.strip() for g in teacher.grade.split(',')]
            class_schedules = Schedule.query.filter(
                Schedule.type == 'class',
                Schedule.title.in_(assigned_grades)
            ).order_by(Schedule.uploaded_at.desc()).all()
    
    return render_template('teacher_dashboard.html', 
                           stats=stats, 
                           now=datetime.utcnow(),
                           personal_schedule=personal_schedule,
                           class_schedules=class_schedules)

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'student':
        return redirect(url_for('index'))
    from models import Attendance, Note, Announcement, DisciplinaryReport, Teacher, Student, TeacherAbsence
    from datetime import datetime
    
    student_record = Student.query.filter_by(user_id=current_user.id).first()
    student_grade = student_record.grade if student_record else None
    
    # Fetch ALL active teacher absences — admin selects the teacher directly
    current_date = datetime.now().date()
    active_absences = TeacherAbsence.query.filter(
        TeacherAbsence.end_date >= current_date
    ).order_by(TeacherAbsence.start_date.asc()).all()
    
    # Attach teacher details to the absence records
    for absence in active_absences:
        teacher = Teacher.query.filter_by(user_id=absence.teacher_id).first()
        absence.teacher_name = f"{teacher.first_name} {teacher.last_name}" if teacher else "مجهول"
        absence.teacher_subject = teacher.subject if teacher else ""

    absences = Attendance.query.filter_by(student_id=current_user.id, present=False).order_by(Attendance.date.desc()).all()
    notes = Note.query.filter_by(student_id=current_user.id).order_by(Note.created_at.desc()).all()
    reports_count = DisciplinaryReport.query.filter_by(student_id=current_user.id).count()
    announcements = Announcement.query.filter(
        Announcement.target_audience.in_(['all', 'students'])
    ).order_by(Announcement.created_at.desc()).limit(5).all()
    
    # 4. Fetch schedule for this student's class
    from models import Schedule
    class_schedule = None
    if student_grade:
        class_schedule = Schedule.query.filter_by(type='class', title=student_grade).order_by(Schedule.uploaded_at.desc()).first()

    return render_template('student_dashboard.html', 
                           absences=absences, 
                           notes=notes, 
                           announcements=announcements, 
                           reports_count=reports_count,
                           teacher_absences=active_absences,
                           class_schedule=class_schedule)

if __name__ == '__main__':
    app.run(debug=True)
