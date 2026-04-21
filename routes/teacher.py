from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from models import User, Teacher, Student, Attendance, Note, Grade, GradeObjection, DisciplinaryReport, db
from utils.helpers import get_class_list
from datetime import datetime

teacher = Blueprint('teacher', __name__)

@teacher.before_request
@login_required
def check_teacher():
    if current_user.role != 'teacher':
        return redirect(url_for('index'))

@teacher.route('/attendance', methods=['GET', 'POST'])
def mark_attendance():
    # Detect the teacher's assigned grade
    teacher_record = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher_record or not teacher_record.grade:
        flash('لم يتم تعيين قسم لك بعد. يرجى التواصل مع الإدارة.')
        return redirect(url_for('teacher_dashboard'))
        
    assigned_grades = [g.strip() for g in teacher_record.grade.split(',')] if teacher_record.grade else []
    
    # Filter by selected class if provided and valid
    selected_class = request.args.get('class')
    if not selected_class or selected_class not in assigned_grades:
        selected_class = assigned_grades[0] if assigned_grades else None
        
    if selected_class:
        students = Student.query.filter_by(grade=selected_class).all()
    else:
        students = []
    
    if request.method == 'POST':
        date_str = request.form.get('date')
        period = request.form.get('period')
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()

        student_ids = [s.user_id for s in students]
        
        # Check if attendance is already recorded for this class in this period/date by ANY teacher
        already_exists = Attendance.query.filter(
            Attendance.student_id.in_(student_ids),
            Attendance.date == date_obj,
            Attendance.period == period
        ).first()

        if already_exists:
            flash(f'⚠️ تم تسجيل حالة الحضور لهذه الحصة ({period}) بتاريخ {date_str} مسبقاً (من قبلك أو من طرف أستاذ آخر). يمنع التكرار.', 'warning')
            return redirect(url_for('teacher.mark_attendance'))

        count_absent = 0
        for student in students:
            status = request.form.get(f'status_{student.user_id}')
            attendance = Attendance(
                student_id=student.user_id,
                teacher_id=current_user.id,
                date=date_obj,
                period=period,
                present=(status == 'present')
            )
            db.session.add(attendance)
            if status != 'present':
                count_absent += 1

        db.session.commit()
        flash(f'✅ تم تسجيل الغياب بنجاح. عدد الغائبين: {count_absent}.', 'success')
        return redirect(url_for('teacher.mark_attendance'))
        
    return render_template('teacher/attendance.html', 
                           students=students, 
                           class_list=assigned_grades,
                           current_class=selected_class,
                           now=datetime.now())

@teacher.route('/search_students')
def search_students():
    query = request.args.get('q', '')
    
    # Enforce grade-level access control
    teacher_record = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher_record or not teacher_record.grade:
        flash('لم يتم تعيين قسم لك بعد. يرجى التواصل مع الإدارة.')
        return redirect(url_for('teacher_dashboard'))
        
    assigned_grades = [g.strip() for g in teacher_record.grade.split(',')] if teacher_record.grade else []
    
    if query:
        # Search students ONLY within the assigned grades
        students = Student.query.filter(
            Student.grade.in_(assigned_grades),
            ((Student.first_name.like(f'%{query}%')) | 
             (Student.last_name.like(f'%{query}%')) | 
             (Student.student_number.like(f'%{query}%')))
        ).all()
        
        # Aggregate data for the template
        results = []
        for student in students:
            # Calculate total absences
            total_absences = Attendance.query.filter_by(
                student_id=student.user_id, 
                present=False
            ).count()
            
            # Get latest notes
            recent_notes = Note.query.filter_by(
                student_id=student.user_id
            ).order_by(Note.created_at.desc()).limit(3).all()
            
            results.append({
                'student': student,
                'total_absences': total_absences,
                'recent_notes': recent_notes
            })
    else:
        results = []
        
    return render_template('teacher/search_students.html', results=results, query=query, class_name=", ".join(assigned_grades))

@teacher.route('/student_record/<int:student_id>')
def student_record(student_id):
    # Enforce grade-level access control
    teacher_record = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher_record or not teacher_record.grade:
        flash('لم يتم تعيين قسم لك بعد.')
        return redirect(url_for('teacher_dashboard'))
        
    student = Student.query.filter_by(user_id=student_id).first_or_404()
    
    assigned_grades = [g.strip() for g in teacher_record.grade.split(',')] if teacher_record.grade else []
    
    # Ensure teacher can only view students in their assigned grades
    if student.grade not in assigned_grades:
        flash('لا تملك صلاحية الوصول لسجل هذا التلميذ.')
        return redirect(url_for('teacher.search_students'))
        
    # Get all absences for this student from ANY teacher or just this teacher?
    # Usually, a student record shows all absences. We'll show all where present=False.
    absences = Attendance.query.filter_by(student_id=student_id, present=False).order_by(Attendance.date.desc()).all()
    
    # Calculate total hours (1 period = 1 hour)
    total_absent_hours = len(absences) * 1
    
    # Map periods to human readable times (1 hour each)
    period_mapping = {
        '1': 'الفترة 1 (08:30 - 09:30)',
        '2': 'الفترة 2 (09:30 - 10:30)',
        '3': 'الفترة 3 (10:30 - 11:30)',
        '4': 'الفترة 4 (11:30 - 12:30)',
        '5': 'الفترة 5 (14:30 - 15:30)',
        '6': 'الفترة 6 (15:30 - 16:30)',
        '7': 'الفترة 7 (16:30 - 17:30)',
        '8': 'الفترة 8 (17:30 - 18:30)'
    }
    
    absence_records = []
    for att in absences:
        att_teacher = Teacher.query.filter_by(user_id=att.teacher_id).first()
        absence_records.append({
            'date': att.date,
            'time_label': period_mapping.get(str(att.period), f'فترة {att.period}'),
            'subject_name': att_teacher.subject if att_teacher and att_teacher.subject else 'غير محددة'
        })
        
    # Get all notes
    notes = Note.query.filter_by(student_id=student_id).order_by(Note.created_at.desc()).all()
    
    return render_template('teacher/student_record.html', 
                           student=student, 
                           absences=absence_records, 
                           total_hours=total_absent_hours, 
                           notes=notes)

@teacher.route('/add_note', methods=['GET', 'POST'])
def add_note():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        content = request.form.get('content')
        note = Note(
            student_id=student_id,
            teacher_id=current_user.id,
            content=content
        )
        db.session.add(note)
        db.session.commit()
        flash('تمت إضافة الملاحظة بنجاح.')
        return redirect(url_for('teacher.search_students'))
    return render_template('teacher/add_note.html')

@teacher.route('/manage_grades')
@login_required
def manage_grades():
    from models import Subject
    teacher_record = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher_record or not teacher_record.grade:
        flash('لم يتم تعيين قسم لك بعد.', 'error')
        return redirect(url_for('teacher_dashboard'))
        
    assigned_grades = [g.strip() for g in teacher_record.grade.split(',')] if teacher_record.grade else []
    
    # Filter by selected class if provided and valid
    selected_class = request.args.get('class')
    if not selected_class or selected_class not in assigned_grades:
        selected_class = assigned_grades[0] if assigned_grades else None
    
    # Get selected semester (default to 1)
    selected_semester = request.args.get('semester', '1', type=int)
        
    if selected_class:
        students = Student.query.filter_by(grade=selected_class).all()
    else:
        students = []
    
    # Determine the level from selected_class
    level = ''
    for l in ['الأولى إعدادي', 'الثانية إعدادي', 'الثالثة إعدادي']:
        if selected_class and l in selected_class:
            level = l
            break
    
    # Fetch subjects for this level
    subjects = Subject.query.filter_by(level=level).order_by(Subject.coefficient.desc()).all() if level else []
    
    # Find the subject that matches the teacher's subject
    teacher_subject = None
    teacher_subject_id = None
    if teacher_record.subject:
        for sub in subjects:
            if sub.name == teacher_record.subject:
                teacher_subject = sub
                teacher_subject_id = sub.id
                break
    
    results = []
    for student in students:
        # Calculate absences
        total_absences = Attendance.query.filter_by(student_id=student.user_id, present=False).count()
        
        # Get latest note
        latest_note = Note.query.filter_by(student_id=student.user_id, teacher_id=current_user.id).order_by(Note.created_at.desc()).first()
        
        # Get grades - try new subject-based first, then legacy
        grade_record = None
        if teacher_subject_id:
            grade_record = Grade.query.filter_by(
                student_id=student.user_id, 
                subject_id=teacher_subject_id,
                semester=selected_semester
            ).first()
        if not grade_record:
            grade_record = Grade.query.filter_by(
                student_id=student.user_id, 
                teacher_id=current_user.id,
                semester=selected_semester
            ).first()
        if not grade_record:
            # Legacy fallback (no semester)
            grade_record = Grade.query.filter_by(
                student_id=student.user_id, 
                teacher_id=current_user.id
            ).first()
        
        results.append({
            'student': student,
            'total_absences': total_absences,
            'latest_note': latest_note.content if latest_note else 'لا توجد ملاحظات',
            'grades': grade_record or {}
        })
        
    return render_template('teacher/manage_grades.html', 
                           results=results, 
                           class_list=assigned_grades, 
                           current_class=selected_class,
                           selected_semester=selected_semester,
                           teacher_subject=teacher_subject)

@teacher.route('/save_grades', methods=['POST'])
@login_required
def save_grades():
    from models import Subject
    data = request.json
    student_id = data.get('student_id')
    semester = data.get('semester', 1)
    
    if not student_id:
        return jsonify({'success': False, 'error': 'Missing student ID'}), 400
        
    # Verify teacher access
    teacher_record = Teacher.query.filter_by(user_id=current_user.id).first()
    student = Student.query.filter_by(user_id=student_id).first()
    
    assigned_grades = [g.strip() for g in teacher_record.grade.split(',')] if teacher_record and teacher_record.grade else []
    
    if not student or not teacher_record or student.grade not in assigned_grades:
        return jsonify({'success': False, 'error': 'Unauthorized access'}), 403
    
    # Find subject_id from teacher's subject
    subject_id = None
    if teacher_record.subject:
        # Determine level from student's grade
        level = ''
        for l in ['الأولى إعدادي', 'الثانية إعدادي', 'الثالثة إعدادي']:
            if l in (student.grade or ''):
                level = l
                break
        if level:
            sub = Subject.query.filter_by(name=teacher_record.subject, level=level).first()
            if sub:
                subject_id = sub.id
        
    # Find or create grade record
    grade_record = None
    if subject_id:
        grade_record = Grade.query.filter_by(student_id=student_id, subject_id=subject_id, semester=semester).first()
    if not grade_record:
        grade_record = Grade.query.filter_by(student_id=student_id, teacher_id=current_user.id, semester=semester).first()
    
    if not grade_record:
        grade_record = Grade(
            student_id=student_id, 
            teacher_id=current_user.id, 
            subject_id=subject_id,
            semester=semester
        )
        db.session.add(grade_record)
    else:
        # Update subject_id and teacher_id if not set
        if not grade_record.subject_id and subject_id:
            grade_record.subject_id = subject_id
        if not grade_record.teacher_id:
            grade_record.teacher_id = current_user.id
        
    # Update fields if provided
    for field in ['exam1', 'exam2', 'exam3', 'exam4', 'activities']:
        if field in data:
            val = data[field]
            setattr(grade_record, field, float(val) if val and str(val).strip() else None)
            
            # Auto-resolve related pending objection
            objection = GradeObjection.query.filter_by(
                student_id=student_id,
                teacher_id=current_user.id,
                exam_field=field,
                status='pending'
            ).first()
            if objection:
                objection.status = 'resolved'
        
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'تم الحفظ بنجاح'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@teacher.route('/objections')
@login_required
def objections():
    # Fetch pending objections for current teacher
    pending_objections = GradeObjection.query.filter_by(teacher_id=current_user.id, status='pending').order_by(GradeObjection.created_at.desc()).all()
    
    objection_data = []
    for obj in pending_objections:
        student = Student.query.filter_by(user_id=obj.student_id).first()
        grade_record = Grade.query.filter_by(student_id=obj.student_id, teacher_id=current_user.id).first()
        
        current_grade = None
        if grade_record and hasattr(grade_record, obj.exam_field):
            current_grade = getattr(grade_record, obj.exam_field)
            
        if student:
            objection_data.append({
                'id': obj.id,
                'student_name': f"{student.first_name} {student.last_name}",
                'student_number': student.student_number,
                'student_id': student.user_id,
                'exam_field': obj.exam_field,
                'current_grade': current_grade,
                'reason': obj.reason,
                'created_at': obj.created_at
            })
            
    return render_template('teacher/objections.html', objections=objection_data)

@teacher.route('/resolve_objection', methods=['POST'])
@login_required
def resolve_objection():
    data = request.json
    objection_id = data.get('objection_id')
    status = data.get('status') # 'resolved' or 'rejected'
    
    if not objection_id or status not in ['resolved', 'rejected']:
        return jsonify({'success': False, 'error': 'بيانات غير صحيحة'}), 400
        
    objection = GradeObjection.query.filter_by(id=objection_id, teacher_id=current_user.id).first()
    if not objection:
        return jsonify({'success': False, 'error': 'طلب الاعتراض غير موجود أو لا تملك صلاحية تعديله'}), 404
        
    objection.status = status
    
    try:
        db.session.commit()
        msg = 'تم إغلاق طلب الاعتراض' if status == 'resolved' else 'تم رفض طلب الاعتراض'
        return jsonify({'success': True, 'message': msg})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@teacher.route('/reports', methods=['GET', 'POST'])
@login_required
def reports():
    teacher_record = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher_record or not teacher_record.grade:
        flash('لم يتم تعيين قسم لك بعد.', 'error')
        return redirect(url_for('teacher_dashboard'))

    assigned_grades = [g.strip() for g in teacher_record.grade.split(',')] if teacher_record.grade else []
    students = Student.query.filter(Student.grade.in_(assigned_grades)).all()
    
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        category = request.form.get('category')
        reason = request.form.get('reason')
        
        if not all([student_id, category, reason]):
            flash('المرجو ملء جميع الحقول المطلوبة.', 'warning')
        else:
            try:
                report = DisciplinaryReport(
                    student_id=student_id,
                    teacher_id=current_user.id,
                    category=category,
                    reason=reason
                )
                db.session.add(report)
                db.session.commit()
                flash('تم إرسال التقرير التأديبي بنجاح.', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'حدث خطأ: {str(e)}', 'error')
        
        return redirect(url_for('teacher.reports'))

    teacher_reports = DisciplinaryReport.query.filter_by(teacher_id=current_user.id).order_by(DisciplinaryReport.created_at.desc()).all()
    
    # Enrich with student names
    for rep in teacher_reports:
        student = Student.query.filter_by(user_id=rep.student_id).first()
        if student:
            rep.student_name = f"{student.first_name} {student.last_name}"
            rep.student_number = student.student_number
        else:
            rep.student_name = "مجهول"
            rep.student_number = "-"

    return render_template('teacher/reports.html', students=students, reports=teacher_reports)
