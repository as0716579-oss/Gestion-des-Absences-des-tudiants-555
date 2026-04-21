from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import User, Teacher, Student, Announcement, Attendance, DisciplinaryReport, Grade, Note, GradeObjection, Subject, db

admin = Blueprint('admin', __name__)

@admin.before_request
@login_required
def check_admin():
    if current_user.role != 'admin':
        return redirect(url_for('index'))

@admin.route('/approvals')
def pending_approvals():
    pending_users = User.query.filter_by(status='pending').all()
    return render_template('admin/approvals.html', users=pending_users)

@admin.route('/document_requests')
def document_requests():
    from models import DocumentRequest
    requests = DocumentRequest.query.order_by(DocumentRequest.created_at.desc()).all()
    
    doc_types = {
        'attestation': 'شهادة مدرسية',
        'notes': 'بيان النقط',
        'departure': 'شهادة المغادرة',
        'results': 'نسخة من النتائج الدراسية',
        'non_interruption': 'شهادة عدم الانقطاع عن الدراسة'
    }
    
    for req in requests:
        req.display_type = doc_types.get(req.document_type, req.document_type)
        student = Student.query.filter_by(user_id=req.student_id).first()
        req.student_name = f"{student.first_name} {student.last_name}" if student else "مجهول"
        req.student_number = student.student_number if student else "-"
        req.grade = student.grade if student else "-"
        
    return render_template('admin/document_requests.html', requests=requests)

@admin.route('/process_document/<int:req_id>', methods=['GET', 'POST'])
def process_document(req_id):
    from models import DocumentRequest
    import os
    from werkzeug.utils import secure_filename
    from datetime import datetime
    
    doc_req = DocumentRequest.query.get_or_404(req_id)
    student = Student.query.filter_by(user_id=doc_req.student_id).first()
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'generate':
            doc_content = request.form.get('generated_content')
            doc_req.status = 'completed'
            doc_req.response_type = 'generated'
            doc_req.generated_content = doc_content
            db.session.commit()
            flash('تم إنشاء وإرسال الوثيقة الآلية بنجاح.', 'success')
            return redirect(url_for('admin.document_requests'))
            
        elif action == 'upload':
            if 'document_file' not in request.files:
                flash('لم يتم اختيار أي ملف', 'error')
                return redirect(url_for('admin.process_document', req_id=req_id))
                
            file = request.files['document_file']
            if file.filename == '':
                flash('لم يتم اختيار أي ملف', 'error')
                return redirect(url_for('admin.process_document', req_id=req_id))
                
            if file:
                filename = secure_filename(f"{doc_req.document_type}_{student.student_number}.pdf")
                upload_folder = 'static/uploads/documents'
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                
                doc_req.status = 'completed'
                doc_req.response_type = 'uploaded'
                doc_req.file_path = file_path
                db.session.commit()
                flash('تم رفع الوثيقة بنجاح.', 'success')
                return redirect(url_for('admin.document_requests'))
                
        elif action == 'reject':
            doc_req.status = 'rejected'
            db.session.commit()
            flash('تم رفض الطلب.', 'warning')
            return redirect(url_for('admin.document_requests'))

    doc_types = {
        'attestation': 'شهادة مدرسية',
        'notes': 'بيان النقط',
        'departure': 'شهادة المغادرة',
        'results': 'نسخة من النتائج الدراسية',
        'non_interruption': 'شهادة عدم الانقطاع عن الدراسة'
    }
    display_type = doc_types.get(doc_req.document_type, doc_req.document_type)
    current_date = datetime.now().strftime('%Y-%m-%d')
    school_year = f"{datetime.now().year-1}/{datetime.now().year}" if datetime.now().month < 9 else f"{datetime.now().year}/{datetime.now().year+1}"
    raw_grades = Grade.query.filter_by(student_id=student.user_id).all()

    # Enrich grades with subject name
    from models import Subject
    grades = []
    for g in raw_grades:
        subject_name = 'غير محددة'
        if g.subject_id:
            sub = Subject.query.get(g.subject_id)
            if sub:
                subject_name = sub.name
        elif g.teacher_id:
            t = Teacher.query.filter_by(user_id=g.teacher_id).first()
            if t and t.subject:
                subject_name = t.subject
        grades.append({
            'subject_name': subject_name,
            'exam1': g.exam1 or 0,
            'exam2': g.exam2 or 0,
            'exam3': g.exam3 or 0,
            'exam4': g.exam4 or 0,
            'activities': g.activities or 0,
        })
    
    return render_template('admin/process_document.html', 
                           req=doc_req, student=student, display_type=display_type, 
                           current_date=current_date, school_year=school_year, grades=grades)

@admin.route('/approve/<int:user_id>/<string:action>')
def handle_approval(user_id, action):
    user = User.query.get_or_404(user_id)
    if action == 'approve':
        user.status = 'active'
        flash(f'تم تفعيل حساب {user.email}')
    elif action == 'reject':
        user.status = 'rejected'
        flash(f'تم رفض حساب {user.email}')
    db.session.commit()
    return redirect(url_for('admin.pending_approvals'))

@admin.route('/announcements', methods=['GET', 'POST'])
def manage_announcements():
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        audience = request.form.get('target_audience', 'all')
        
        new_announcement = Announcement(
            title=title,
            content=content,
            type='admin',
            target_audience=audience
        )
        db.session.add(new_announcement)
        db.session.commit()
        flash('تم نشر الإعلان بنجاح.')
        return redirect(url_for('admin.manage_announcements'))
        
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return render_template('admin/announcements.html', announcements=announcements)

@admin.route('/teachers', methods=['GET', 'POST'])
def manage_teachers():
    if request.method == 'POST':
        massar = request.form.get('massar', '').strip()
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        cin = request.form.get('cin', '').strip()
        email = request.form.get('email', '').strip() # Personal email for recovery
        grades = request.form.getlist('grades') # Support multiple classes
        grade_str = ", ".join(grades) if grades else ""
        subject = request.form.get('subject', '').strip()
        
        from sqlalchemy import func
        
        # Check if any of the selected grades are already assigned to another teacher for the SAME subject
        for grade in grades:
            # We search if any OTHER teacher has this exact grade in their list AND the same subject
            existing_teachers = Teacher.query.filter(
                Teacher.grade.like(f'%{grade}%'),
                Teacher.subject == subject
            ).all()
            for ext_t in existing_teachers:
                if ext_t.user.email != massar:
                    # It's another teacher teaching the same subject for the same grade
                    flash(f'القسم {grade} مسند مسبقاً للأستاذ {ext_t.first_name} {ext_t.last_name} في مادة {subject}. لا يمكن إسناده لأستاذين تفادياً للتكرار.', 'error')
                    return redirect(url_for('admin.manage_teachers'))

        existing_user = User.query.filter(func.lower(User.email) == func.lower(massar)).first()
        if not existing_user:
            # Maybe they typed the wrong massar but the same CIN? Let's check CIN robustly
            existing_teacher_by_cin = Teacher.query.filter(func.lower(Teacher.national_id) == func.lower(cin)).first()
            if existing_teacher_by_cin:
                existing_user = existing_teacher_by_cin.user

        if existing_user:
            if existing_user.role == 'teacher':
                existing_teacher = Teacher.query.filter_by(user_id=existing_user.id).first()
                if existing_teacher:
                    # Append new grades without duplicates
                    current_grades = [g.strip() for g in existing_teacher.grade.split(',')] if existing_teacher.grade else []
                    for g in grades:
                        if g not in current_grades:
                            current_grades.append(g)
                    
                    existing_teacher.grade = ", ".join(current_grades)
                    db.session.commit()
                    flash(f'تم التعرف على الأستاذ(ة) {existing_teacher.first_name} مسبقاً، وتمت إضافة الأقسام الجديدة بنجاح.', 'success')
                else:
                    # User exists and is a teacher, but teacher profile is missing
                    new_teacher = Teacher(
                        user_id=existing_user.id, 
                        first_name=first_name, 
                        last_name=last_name, 
                        national_id=cin,
                        grade=grade_str,
                        subject=subject
                    )
                    db.session.add(new_teacher)
                    db.session.commit()
                    flash(f'تم استكمال بيانات الأستاذ {first_name} وإضافة مراتبه بنجاح.', 'success')
            else:
                flash('رقم مسار هذا مسجل مسبقاً بحساب ليس لأستاذ (مثل تلميذ أو مدير). يرجى التأكد من الرقم.', 'error')
            return redirect(url_for('admin.manage_teachers'))
        else:
            existing_cin = Teacher.query.filter(func.lower(Teacher.national_id) == func.lower(cin)).first()
            if existing_cin:
                flash(f'رقم البطاقة الوطنية (كلمة المرور) مسجل مسبقاً للأستاذ {existing_cin.first_name} {existing_cin.last_name}. لا يمكن استخدامه مرة أخرى لحساب جديد.', 'error')
                return redirect(url_for('admin.manage_teachers'))
                
            from werkzeug.security import generate_password_hash
            user = User(
                email=massar, 
                password_hash=generate_password_hash(cin), # CIN as password
                role='teacher', 
                status='active',
                recovery_email=email
            )
            db.session.add(user)
            db.session.commit()
            
            teacher = Teacher(
                user_id=user.id, 
                first_name=first_name, 
                last_name=last_name, 
                national_id=cin,
                grade=grade_str,
                subject=subject
            )
            db.session.add(teacher)
            db.session.commit()
            flash('تم إضافة الأستاذ بنجاح.')
            return redirect(url_for('admin.manage_teachers'))

    teachers = Teacher.query.all()
    class_list = get_class_list()
    # Fetch all unique subject names from the Subject model for the dropdown
    all_subjects_q = Subject.query.order_by(Subject.level, Subject.coefficient.desc()).all()
    # Deduplicate by name while preserving order
    seen = set()
    all_subjects = []
    for s in all_subjects_q:
        if s.name not in seen:
            seen.add(s.name)
            all_subjects.append(s.name)
    return render_template('admin/manage_teachers.html', teachers=teachers, class_list=class_list, all_subjects=all_subjects)

@admin.route('/delete-teacher/<int:user_id>')
def delete_teacher(user_id):
    teacher = Teacher.query.filter_by(user_id=user_id).first()
    if teacher:
        user = User.query.get(user_id)
        db.session.delete(teacher)
        db.session.delete(user)
        db.session.commit()
        flash('تم حذف الأستاذ بنجاح.')
    return redirect(url_for('admin.manage_teachers'))

@admin.route('/students')
def manage_students():
    search_query = request.args.get('search', '').strip()
    if search_query:
        from sqlalchemy import or_
        students = Student.query.filter(
            or_(
                Student.first_name.ilike(f'%{search_query}%'),
                Student.last_name.ilike(f'%{search_query}%'),
                Student.student_number.ilike(f'%{search_query}%'),
                Student.grade.ilike(f'%{search_query}%')
            )
        ).all()
    else:
        students = Student.query.all()
    return render_template('admin/students.html', students=students, search_query=search_query)

@admin.route('/student/<int:student_id>')
def student_record(student_id):
    student = Student.query.filter_by(user_id=student_id).first_or_404()
    
    # Get all absences for this student across all teachers
    absences = Attendance.query.filter_by(student_id=student_id, present=False).order_by(Attendance.date.desc()).all()
    total_absent_hours = len(absences)
    
    period_mapping = {
        '1': 'الفترة 1 (08:30 - 09:30)', '2': 'الفترة 2 (09:30 - 10:30)',
        '3': 'الفترة 3 (10:30 - 11:30)', '4': 'الفترة 4 (11:30 - 12:30)',
        '5': 'الفترة 5 (14:30 - 15:30)', '6': 'الفترة 6 (15:30 - 16:30)',
        '7': 'الفترة 7 (16:30 - 17:30)', '8': 'الفترة 8 (17:30 - 18:30)'
    }
    
    absence_records = []
    for att in absences:
        teacher = Teacher.query.filter_by(user_id=att.teacher_id).first()
        absence_records.append({
            'date': att.date,
            'time_label': period_mapping.get(str(att.period), f'فترة {att.period}'),
            'teacher_name': f"{teacher.first_name} {teacher.last_name}" if teacher else "مجهول",
            'subject_name': teacher.subject if teacher and teacher.subject else 'غير محددة'
        })
        
    # Get all disciplinary reports
    reports = DisciplinaryReport.query.filter_by(student_id=student_id).order_by(DisciplinaryReport.created_at.desc()).all()
    for rep in reports:
        teacher = Teacher.query.filter_by(user_id=rep.teacher_id).first()
        rep.teacher_name = f"{teacher.first_name} {teacher.last_name}" if teacher else "الإدارة"
        
    # Get all grades
    grades = Grade.query.filter_by(student_id=student_id).all()
    for grade in grades:
        teacher = Teacher.query.filter_by(user_id=grade.teacher_id).first()
        grade.teacher_name = f"{teacher.first_name} {teacher.last_name}" if teacher else "مجهول"
        grade.teacher_subject = teacher.subject if teacher else "مادة غير محددة"
        
    # Get all notes
    notes = Note.query.filter_by(student_id=student_id).order_by(Note.created_at.desc()).all()
    for note in notes:
        teacher = Teacher.query.filter_by(user_id=note.teacher_id).first()
        note.teacher_name = f"{teacher.first_name} {teacher.last_name}" if teacher else "مجهول"
        
    return render_template('admin/student_record.html', 
                           student=student, 
                           absences=absence_records, 
                           total_absent_hours=total_absent_hours,
                           reports=reports,
                           grades=grades,
                           notes=notes)

import pandas as pd
from docx import Document
import io

from utils.helpers import get_class_list

@admin.route('/import-students', methods=['GET', 'POST'])
def import_students():
    class_list = get_class_list()
    selected_class = request.args.get('class', class_list[0])
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('لم يتم اختيار ملف.')
            return redirect(request.url)
        
        file = request.files['file']
        class_name = request.form.get('class_name')
        
        if file.filename == '':
            flash('لم يتم اختيار ملف.')
            return redirect(request.url)

        try:
            df = None
            if file.filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(file)
            elif file.filename.endswith('.docx'):
                doc = Document(file)
                data = []
                for table in doc.tables:
                    for row in table.rows:
                        data.append([cell.text.strip() for cell in row.cells])
                if data:
                    df = pd.DataFrame(data[1:], columns=data[0])
            
            if df is not None:
                # Expected columns: رقم مسار, الاسم الشخصي, الاسم العائلي
                # Optional: رقم البطاقة (CIN), البريد الإلكتروني
                count = 0
                for _, row in df.iterrows():
                    massar = str(row.get('رقم مسار', '')).strip()
                    first_name = str(row.get('الاسم الشخصي', '')).strip()
                    last_name = str(row.get('الاسم العائلي', '')).strip()
                    cin = str(row.get('رقم البطاقة', row.get('CIN', massar))).strip()
                    personal_email = str(row.get('البريد الإلكتروني', row.get('Email', ''))).strip()
                    
                    if massar and first_name:
                        # Check if user already exists
                        user = User.query.filter_by(email=massar).first()
                        if not user:
                            from werkzeug.security import generate_password_hash
                            user = User(
                                email=massar,
                                password_hash=generate_password_hash(cin),
                                role='student',
                                status='active',
                                recovery_email=personal_email
                            )
                            db.session.add(user)
                            db.session.commit()
                            
                            # Create student profile
                            student = Student(
                                user_id=user.id,
                                first_name=first_name,
                                last_name=last_name,
                                student_number=massar,
                                national_id=cin,
                                grade=class_name
                            )
                            db.session.add(student)
                            count += 1
                
                db.session.commit()
                flash(f'تم استيراد {count} تلميذاً بنجاح. كلمة المرور الافتراضية هي رقم البطاقة/مسار.')
            else:
                flash('صيغة الملف غير مدعومة أو الملف فارغ.')
        except Exception as e:
            db.session.rollback()
            flash(f'خطأ أثناء معالجة الملف: {str(e)}')
            
    students = Student.query.filter_by(grade=selected_class).all()
    return render_template('admin/import_students.html', 
                           students=students, 
                           current_class=selected_class,
                           class_list=class_list)

@admin.route('/delete-student/<int:user_id>')
def delete_student(user_id):
    student = Student.query.filter_by(user_id=user_id).first()
    if student:
        grade = student.grade
        user = User.query.get(user_id)
        db.session.delete(student)
        db.session.delete(user)
        db.session.commit()
        flash('تم حذف التلميذ بنجاح.')
        return redirect(url_for('admin.import_students', **{'class': grade}))
    return redirect(url_for('admin.import_students'))

@admin.route('/delete-all-students/<string:grade>')
def delete_all_students(grade):
    students = Student.query.filter_by(grade=grade).all()
    count = len(students)
    for s in students:
        user = User.query.get(s.user_id)
        db.session.delete(s)
        db.session.delete(user)
    db.session.commit()
    flash(f'تم حذف جميع تلاميذ قسم {grade} ({count} تلميذ).')
    return redirect(url_for('admin.import_students', **{'class': grade}))

@admin.route('/add-student-manual', methods=['POST'])
def add_student_manual():
    massar = request.form.get('massar')
    first_name = request.form.get('first_name')
    last_name = request.form.get('last_name')
    cin = request.form.get('cin')
    email = request.form.get('email') # Personal email for recovery
    grade = request.form.get('grade')
    
    if User.query.filter_by(email=massar).first():
        flash('رقم مسار هذا مسجل مسبقاً.')
    else:
        from werkzeug.security import generate_password_hash
        user = User(
            email=massar, 
            password_hash=generate_password_hash(cin), # CIN as password
            role='student', 
            status='active',
            recovery_email=email
        )
        db.session.add(user)
        db.session.commit()
        
        student = Student(
            user_id=user.id, 
            first_name=first_name, 
            last_name=last_name, 
            student_number=massar, 
            national_id=cin,
            grade=grade
        )
        db.session.add(student)
        db.session.commit()
        flash('تم إضافة التلميذ بنجاح وبإمكانه الدخول برقم CIN.')
    return redirect(url_for('admin.import_students', **{'class': grade}))

@admin.route('/declare_absence/<int:teacher_id>', methods=['GET', 'POST'])
@login_required
def declare_absence(teacher_id):
    from models import TeacherAbsence
    from datetime import datetime
    
    teacher = Teacher.query.filter_by(user_id=teacher_id).first_or_404()
    
    if request.method == 'POST':
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        reason = request.form.get('reason')
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if start_date > end_date:
                flash('تاريخ النهاية يجب أن يكون بعد أو يوافق تاريخ البداية', 'error')
                return redirect(url_for('admin.declare_absence', teacher_id=teacher_id))
                
            absence = TeacherAbsence(
                teacher_id=teacher_id,
                start_date=start_date,
                end_date=end_date,
                reason=reason
            )
            db.session.add(absence)
            db.session.commit()
            
            flash('تم إعلان غياب الأستاذ بنجاح. سيظهر الخبر للتلاميذ المعنيين.', 'success')
            return redirect(url_for('admin.manage_teachers'))
            
        except ValueError:
            flash('خطأ في صيغة التاريخ المدخلة', 'error')
            return redirect(url_for('admin.declare_absence', teacher_id=teacher_id))
            
    return render_template('admin/declare_absence.html', teacher=teacher)

@admin.route('/manage_schedules', methods=['GET'])
@login_required
def manage_schedules():
    from models import Schedule
    from utils.helpers import get_class_list
    class_list = get_class_list()
    teachers = Teacher.query.order_by(Teacher.first_name).all()
    schedules = Schedule.query.order_by(Schedule.uploaded_at.desc()).all()
    
    return render_template('admin/manage_schedules.html', 
                           class_list=class_list, 
                           teachers=teachers, 
                           schedules=schedules)

@admin.route('/upload_schedule', methods=['POST'])
@login_required
def upload_schedule():
    import os
    from werkzeug.utils import secure_filename
    from models import Schedule
    
    schedule_type = request.form.get('type') # 'class' or 'teacher'
    
    if 'schedule_file' not in request.files:
        flash('لم يتم اختيار أي ملف', 'error')
        return redirect(url_for('admin.manage_schedules'))
        
    file = request.files['schedule_file']
    if file.filename == '':
        flash('لم يتم اختيار أي ملف', 'error')
        return redirect(url_for('admin.manage_schedules'))
        
    # الاعتماد على اسم الملف لتحديد القسم أو الأستاذ
    target_name = os.path.splitext(file.filename)[0].strip()
        
    if not target_name:
        flash('اسم الملف غير صالح، يرجى التأكد من تسمية الملف بشكل صحيح', 'error')
        return redirect(url_for('admin.manage_schedules'))
        
    # Validation logic
    if schedule_type == 'class':
        from utils.helpers import get_class_list
        valid_classes = get_class_list()
        if target_name not in valid_classes:
            flash(f'القسم "{target_name}" غير مسجل في النظام. يرجى التأكد من أن اسم الملف يطابق اسم القسم تماماً.', 'error')
            return redirect(url_for('admin.manage_schedules'))
    elif schedule_type == 'teacher':
        from models import Teacher
        teachers = Teacher.query.all()
        valid_teacher_names = [f"{t.first_name} {t.last_name}".strip() for t in teachers]
        if target_name not in valid_teacher_names:
            flash(f'الأستاذ "{target_name}" غير مسجل في النظام. يرجى التأكد من كتابة الاسم الكامل تماماً كما هو مقيد لدى الإدارة.', 'error')
            return redirect(url_for('admin.manage_schedules'))

    if file:
        # Create directories if they don't exist
        upload_folder = os.path.join('static', 'uploads', 'schedules', schedule_type)
        os.makedirs(upload_folder, exist_ok=True)
        
        # Keep original extension
        ext = os.path.splitext(file.filename)[1]
        
        # Save file with a safe but unique name (we retain the arabic target_name in DB)
        import time
        safe_filename = secure_filename(f"{schedule_type}_{int(time.time())}{ext}")
        file_path = os.path.join(upload_folder, safe_filename)
        file.save(file_path)
        
        # Normalize path for DB (use forward slashes for URL compatibility)
        db_path = file_path.replace('\\', '/')
        
        # Save to DB
        new_schedule = Schedule(
            title=target_name,
            type=schedule_type,
            file_path=db_path
        )
        db.session.add(new_schedule)
        db.session.commit()
        
        flash('تم رفع استعمال الزمن بنجاح', 'success')
        return redirect(url_for('admin.manage_schedules'))
        
@admin.route('/delete_schedule/<int:schedule_id>', methods=['POST'])
@login_required
def delete_schedule(schedule_id):
    from models import Schedule
    import os
    
    schedule = Schedule.query.get_or_404(schedule_id)
    
    # Try to remove the file (handle both slash types for safety)
    try:
        normalized_path = schedule.file_path.replace('/', os.sep).replace('\\', os.sep)
        if os.path.exists(normalized_path):
            os.remove(normalized_path)
    except Exception as e:
        print(f"Error removing file: {e}")
        
    db.session.delete(schedule)
    db.session.commit()
    flash('تم حذف استعمال الزمن بنجاح', 'success')
    
    return redirect(url_for('admin.manage_schedules'))

# ==================== SUBJECTS MANAGEMENT ====================

@admin.route('/subjects')
def manage_subjects():
    level_filter = request.args.get('level', 'الأولى إعدادي')
    levels = ['الأولى إعدادي', 'الثانية إعدادي', 'الثالثة إعدادي']
    subjects = Subject.query.filter_by(level=level_filter).order_by(Subject.coefficient.desc()).all()
    return render_template('admin/manage_subjects.html', subjects=subjects, levels=levels, current_level=level_filter)

@admin.route('/subjects/add', methods=['POST'])
def add_subject():
    name = request.form.get('name', '').strip()
    level = request.form.get('level', '').strip()
    coefficient = request.form.get('coefficient', 1, type=int)
    regional_coefficient = request.form.get('regional_coefficient', type=int)
    
    if not name or not level:
        flash('يرجى ملء جميع الحقول المطلوبة.', 'error')
        return redirect(url_for('admin.manage_subjects', level=level))
    
    existing = Subject.query.filter_by(name=name, level=level).first()
    if existing:
        flash(f'المادة "{name}" موجودة بالفعل في مستوى {level}.', 'error')
        return redirect(url_for('admin.manage_subjects', level=level))
    
    sub = Subject(name=name, level=level, coefficient=coefficient, regional_coefficient=regional_coefficient if regional_coefficient else None)
    db.session.add(sub)
    db.session.commit()
    flash(f'تمت إضافة المادة "{name}" بنجاح.', 'success')
    return redirect(url_for('admin.manage_subjects', level=level))

@admin.route('/subjects/edit/<int:subject_id>', methods=['POST'])
def edit_subject(subject_id):
    sub = Subject.query.get_or_404(subject_id)
    sub.name = request.form.get('name', sub.name).strip()
    sub.coefficient = request.form.get('coefficient', sub.coefficient, type=int)
    regional = request.form.get('regional_coefficient', type=int)
    sub.regional_coefficient = regional if regional else None
    db.session.commit()
    flash(f'تم تعديل المادة "{sub.name}" بنجاح.', 'success')
    return redirect(url_for('admin.manage_subjects', level=sub.level))

@admin.route('/subjects/delete/<int:subject_id>', methods=['POST'])
def delete_subject(subject_id):
    sub = Subject.query.get_or_404(subject_id)
    level = sub.level
    db.session.delete(sub)
    db.session.commit()
    flash('تم حذف المادة بنجاح.', 'success')
    return redirect(url_for('admin.manage_subjects', level=level))
