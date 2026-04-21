from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import User, Teacher, Student, db
from werkzeug.security import check_password_hash, generate_password_hash

auth = Blueprint('auth', __name__)

@auth.route('/teacher/login', methods=['GET', 'POST'])
def teacher_login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        user = User.query.filter_by(email=email, role='teacher').first()
        
        if user and check_password_hash(user.password_hash, password):
            if user.status == 'active':
                login_user(user)
                return redirect(url_for('teacher_dashboard'))
            elif user.status == 'pending':
                flash('حسابك قيد المراجعة من قبل الإدارة.')
            else:
                flash('تم رفض طلب انضمامك.')
        else:
            flash('البريد الإلكتروني أو كلمة المرور غير صحيحة.')
            
    return render_template('teacher_login.html')

@auth.route('/teacher/register', methods=['GET', 'POST'])
def teacher_register():
    if request.method == 'POST':
        try:
            email = request.form.get('email')
            password = request.form.get('password')
            first_name = request.form.get('first_name')
            last_name = request.form.get('last_name')
            national_id = request.form.get('national_id')

            if not all([email, password, first_name, last_name, national_id]):
                flash('يرجى ملء جميع الحقول المطلوبة.')
                return redirect(url_for('auth.teacher_register'))

            if User.query.filter_by(email=email).first():
                flash('هذا البريد الإلكتروني مسجل مسبقاً.')
                return redirect(url_for('auth.teacher_register'))
                
            new_user = User(
                email=email,
                password_hash=generate_password_hash(password),
                role='teacher',
                status='pending'
            )
            db.session.add(new_user)
            db.session.commit()
            
            new_teacher = Teacher(
                user_id=new_user.id,
                first_name=first_name,
                last_name=last_name,
                national_id=national_id
            )
            db.session.add(new_teacher)
            db.session.commit()
            
            flash('تم تسجيل طلبك بنجاح. يرجى انتظار تفعيل الحساب من قبل الإدارة.')
            return redirect(url_for('auth.unified_login'))
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ أثناء التسجيل: {str(e)}')
            print(f"Registration Error: {e}")
            return redirect(url_for('auth.teacher_register'))
            
    return render_template('teacher_register.html')

@auth.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        user = User.query.filter_by(email=email, role='student').first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('student_dashboard'))
        else:
            flash('البريد الإلكتروني أو كلمة المرور غير صحيحة.')
            
    return render_template('student_login.html')

@auth.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        try:
            email = request.form.get('email')
            password = request.form.get('password')
            first_name = request.form.get('first_name')
            last_name = request.form.get('last_name')
            student_number = request.form.get('student_number')

            if not all([email, password, first_name, last_name, student_number]):
                flash('يرجى ملء جميع الحقول.')
                return redirect(url_for('auth.student_register'))

            if User.query.filter_by(email=email).first():
                flash('هذا البريد الإلكتروني مسجل مسبقاً.')
                return redirect(url_for('auth.student_register'))
                
            new_user = User(
                email=email,
                password_hash=generate_password_hash(password),
                role='student',
                status='active'
            )
            db.session.add(new_user)
            db.session.commit()
            
            new_student = Student(
                user_id=new_user.id,
                first_name=first_name,
                last_name=last_name,
                student_number=student_number
            )
            db.session.add(new_student)
            db.session.commit()
            
            flash('تم إنشاء حسابك بنجاح. يمكنك الدخول الآن.')
            return redirect(url_for('auth.unified_login'))
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ أثناء التسجيل: {str(e)}')
            print(f"Registration Error: {e}")
            return redirect(url_for('auth.student_register'))
            
    return render_template('student_register.html')

@auth.route('/login', methods=['GET', 'POST'])
def unified_login():
    if current_user.is_authenticated:
        if current_user.role == 'admin': return redirect(url_for('admin_dashboard'))
        if current_user.role == 'teacher': return redirect(url_for('teacher_dashboard'))
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        identifier = request.form.get('email', '').strip() # This is the Massar number
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'student')
        
        user = User.query.filter_by(email=identifier, role=role).first()
        
        if user and check_password_hash(user.password_hash, password):
            if role == 'teacher' and user.status != 'active':
                if user.status == 'pending':
                    flash('حسابك قيد المراجعة من قبل الإدارة.')
                else:
                    flash('تم رفض طلب انضمامك.')
                return redirect(url_for('auth.unified_login'))
            
            login_user(user)
            if role == 'admin': return redirect(url_for('admin_dashboard'))
            if role == 'teacher': return redirect(url_for('teacher_dashboard'))
            return redirect(url_for('student_dashboard'))
        else:
            flash('بيانات الدخول غير صحيحة لهذه الصفة. يرجى التأكد من رقم مسار والقن القن السري.')
            
    return render_template('login.html')

@auth.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    return redirect(url_for('auth.unified_login')) # Redirect legacy login to unified

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

def send_reset_email(email, token):
    sender_email = os.getenv('SMTP_USER', 'as0716579@gmail.com')
    sender_password = os.getenv('SMTP_PASS', 'nfsd ufdl vjuc hscq')
    smtp_server = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', 587))
    
    reset_url = url_for('auth.reset_password', token=token, _external=True)
    
    message = MIMEMultipart("alternative")
    message["Subject"] = "استعادة كلمة المرور - ثانوية الإمام مالك"
    message["From"] = sender_email
    message["To"] = email

    html = f"""
    <div dir="rtl" style="font-family: 'Cairo', sans-serif; text-align: right; padding: 20px; border: 1px solid #e2e8f0; border-radius: 10px;">
        <h2 style="color: #1e3a8a;">ثانوية الإمام مالك</h2>
        <p>لقد تلقينا طلباً لاستعادة كلمة المرور الخاصة بحسابك.</p>
        <p>يرجى النقر على الزر أدناه لتغيير كلمة المرور:</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_url}" style="background-color: #059669; color: white; padding: 12px 25px; text-decoration: none; border-radius: 5px; font-weight: bold;">تغيير كلمة المرور</a>
        </div>
        <p style="color: #64748b; font-size: 0.9rem;">إذا لم تطلب هذا التغيير، يمكنك تجاهل هذا البريد الإلكتروني بأمان.</p>
    </div>
    """
    message.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, email, message.as_string())
        return True
    except Exception as e:
        print(f"Email Error: {e}")
        return False

@auth.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        try:
            massar = request.form.get('massar', '').strip()
            cin = request.form.get('cin', '').strip()
            recovery_email = request.form.get('email', '').strip()
            
            from sqlalchemy import func
            user = User.query.filter(func.lower(User.email) == func.lower(massar)).first()
            
            is_valid = False
            if user and user.recovery_email and user.recovery_email.lower() == recovery_email.lower():
                if user.role == 'teacher':
                    teacher = Teacher.query.filter_by(user_id=user.id).first()
                    if teacher and teacher.national_id and teacher.national_id.lower() == cin.lower():
                        is_valid = True
                elif user.role == 'student':
                    student = Student.query.filter_by(user_id=user.id).first()
                    if student and student.national_id and student.national_id.lower() == cin.lower():
                        is_valid = True
                elif user.role == 'admin':
                    is_valid = True # Admin might not have a separate profile with CIN
            
            if is_valid:
                import secrets
                token = secrets.token_hex(16)
                user.reset_token = token
                db.session.commit()
                
                if send_reset_email(recovery_email, token):
                    flash('تم إرسال رابط استعادة كلمة المرور إلى بريدك الإلكتروني بنجاح.', 'success')
                else:
                    flash('حدث خطأ أثناء إرسال البريد الإلكتروني. يرجى المحاولة لاحقاً.', 'error')
            else:
                flash('المعلومات المدخلة غير متطابقة مع سجلاتنا. المرجو التأكد من صحة رقم مسار، رقم البطاقة الوطنية والبريد الإلكتروني.', 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ: {str(e)}')
    return render_template('forgot_password.html')

@auth.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user:
        flash('رابط غير صالح أو انتهت صلاحيته.', 'error')
        return redirect(url_for('auth.forgot_password'))
        
    # Get user details for display
    full_name = "مستخدم"
    if user.role == 'teacher':
        teacher = Teacher.query.filter_by(user_id=user.id).first()
        if teacher: full_name = f"{teacher.first_name} {teacher.last_name}"
    elif user.role == 'student':
        student = Student.query.filter_by(user_id=user.id).first()
        if student: full_name = f"{student.first_name} {student.last_name}"
        
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not password or password != confirm_password:
            flash('كلمتا المرور غير متطابقتين.', 'error')
            return render_template('reset_password.html', user=user, full_name=full_name)
            
        user.password_hash = generate_password_hash(password)
        user.reset_token = None
        db.session.commit()
        flash('تم تحديث كلمة المرور بنجاح. يمكنك الآن تسجيل الدخول.', 'success')
        return redirect(url_for('auth.unified_login'))
    return render_template('reset_password.html', user=user, full_name=full_name)
