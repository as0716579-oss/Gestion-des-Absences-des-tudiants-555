from flask import Blueprint, render_template, redirect, url_for, send_file, make_response, request, jsonify, flash
from flask_login import login_required, current_user
from models import Attendance, Note, Teacher, Student, Grade, GradeObjection, DisciplinaryReport, User, db
from utils.pdf_generator import generate_absence_report
import io

student = Blueprint('student', __name__)

@student.before_request
@login_required
def check_student():
    if current_user.role != 'student':
        return redirect(url_for('index'))

@student.route('/absences')
def absence_details():
    raw_absences = Attendance.query.filter_by(student_id=current_user.id, present=False).order_by(Attendance.date.desc()).all()
    absences = []
    for att in raw_absences:
        teacher = Teacher.query.filter_by(user_id=att.teacher_id).first()
        absences.append({
            'date': att.date,
            'period': att.period,
            'subject_name': teacher.subject if teacher and teacher.subject else 'غير محددة',
            'teacher_name': f"{teacher.first_name} {teacher.last_name}" if teacher else 'غير محدد'
        })
    return render_template('student/absences.html', absences=absences)

@student.route('/download_absences')
def download_absences():
    absences = Attendance.query.filter_by(student_id=current_user.id, present=False).order_by(Attendance.date.desc()).all()
    student_info = Student.query.get(current_user.id)
    
    full_name = f"{student_info.first_name} {student_info.last_name}"
    pdf_content = generate_absence_report(full_name, student_info.student_number, absences)
    
    response = make_response(pdf_content)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=absences_{student_info.student_number}.pdf'
    return response

@student.route('/feedback')
def feedback():
    notes = Note.query.filter_by(student_id=current_user.id).order_by(Note.created_at.desc()).all()
    return render_template('student/feedback.html', notes=notes)

@student.route('/grades')
def grades():
    from models import Subject
    
    student_record = Student.query.filter_by(user_id=current_user.id).first()
    if not student_record:
        return render_template('student/grades.html', grade_data=[], semester_avg=None, semester_avg2=None, annual_avg=None, pending_objections={}, student_level='')
    
    # Determine the student's level (e.g., "الأولى إعدادي") from their grade (e.g., "الأولى إعدادي 3")
    student_grade = student_record.grade or ''
    student_level = ''
    for level in ['الأولى إعدادي', 'الثانية إعدادي', 'الثالثة إعدادي']:
        if level in student_grade:
            student_level = level
            break
    
    # Fetch subjects for this level
    subjects = Subject.query.filter_by(level=student_level).order_by(Subject.coefficient.desc()).all() if student_level else []
    
    # Fetch existing objections
    objections = GradeObjection.query.filter_by(student_id=current_user.id, status='pending').all()
    pending_objections = {(obj.teacher_id, obj.exam_field): True for obj in objections}
    
    # Build grade data per subject per semester
    grade_data = []
    semester1_total = 0
    semester1_coeff = 0
    semester2_total = 0
    semester2_coeff = 0
    
    for sub in subjects:
        # Find grade for semester 1
        grade_s1 = Grade.query.filter_by(student_id=current_user.id, subject_id=sub.id, semester=1).first()
        # Find grade for semester 2
        grade_s2 = Grade.query.filter_by(student_id=current_user.id, subject_id=sub.id, semester=2).first()
        
        # Also try legacy grades (linked by teacher, no subject_id)
        if not grade_s1:
            # Legacy: find a grade from a teacher whose subject matches this subject name
            all_legacy = Grade.query.filter_by(student_id=current_user.id, subject_id=None).all()
            for lg in all_legacy:
                teacher = Teacher.query.filter_by(user_id=lg.teacher_id).first()
                if teacher and teacher.subject == sub.name and (lg.semester == 1 or lg.semester is None):
                    grade_s1 = lg
                    break
        
        def calc_avg(grade_record):
            if not grade_record:
                return None
            vals = []
            for f in ['exam1', 'exam2', 'exam3', 'exam4', 'activities']:
                v = getattr(grade_record, f, None)
                if v is not None:
                    vals.append(v)
            return round(sum(vals) / len(vals), 2) if vals else None
        
        avg_s1 = calc_avg(grade_s1)
        avg_s2 = calc_avg(grade_s2)
        
        # Find teacher name
        teacher_name = 'غير محدد'
        teacher_id = None
        if grade_s1 and grade_s1.teacher_id:
            teacher = Teacher.query.filter_by(user_id=grade_s1.teacher_id).first()
            if teacher:
                teacher_name = f"{teacher.first_name} {teacher.last_name}"
                teacher_id = teacher.user_id
        elif grade_s2 and grade_s2.teacher_id:
            teacher = Teacher.query.filter_by(user_id=grade_s2.teacher_id).first()
            if teacher:
                teacher_name = f"{teacher.first_name} {teacher.last_name}"
                teacher_id = teacher.user_id
        else:
            # Try finding any teacher who teaches this subject for this student's grade
            all_teachers = Teacher.query.all()
            for t in all_teachers:
                if t.subject == sub.name and t.grade and student_grade in [g.strip() for g in t.grade.split(',')]:
                    teacher_name = f"{t.first_name} {t.last_name}"
                    teacher_id = t.user_id
                    break
        
        # Accumulate for semester averages
        if avg_s1 is not None:
            semester1_total += avg_s1 * sub.coefficient
            semester1_coeff += sub.coefficient
        if avg_s2 is not None:
            semester2_total += avg_s2 * sub.coefficient
            semester2_coeff += sub.coefficient
        
        grade_data.append({
            'subject_name': sub.name,
            'coefficient': sub.coefficient,
            'teacher_name': teacher_name,
            'teacher_id': teacher_id,
            'grade_s1': grade_s1,
            'grade_s2': grade_s2,
            'avg_s1': avg_s1,
            'avg_s2': avg_s2,
        })
    
    semester_avg = round(semester1_total / semester1_coeff, 2) if semester1_coeff > 0 else None
    semester_avg2 = round(semester2_total / semester2_coeff, 2) if semester2_coeff > 0 else None
    annual_avg = round((semester_avg + semester_avg2) / 2, 2) if semester_avg is not None and semester_avg2 is not None else None
    
    return render_template('student/grades.html', 
                           grade_data=grade_data, 
                           semester_avg=semester_avg, 
                           semester_avg2=semester_avg2, 
                           annual_avg=annual_avg,
                           pending_objections=pending_objections,
                           student_level=student_level)

@student.route('/submit_objection', methods=['POST'])
def submit_objection():
    data = request.json
    teacher_id = data.get('teacher_id')
    exam_field = data.get('exam_field')
    reason = data.get('reason', '')
    
    if not teacher_id or not exam_field:
        return jsonify({'success': False, 'error': 'بيانات مفقودة'}), 400
        
    # Check if a pending objection already exists for this field to prevent spam
    existing = GradeObjection.query.filter_by(
        student_id=current_user.id, 
        teacher_id=teacher_id, 
        exam_field=exam_field, 
        status='pending'
    ).first()
    
    if existing:
        return jsonify({'success': False, 'error': 'يوجد طلب اعتراض قيد المراجعة مسبقاً لهذا الفرض'}), 400
        
    objection = GradeObjection(
        student_id=current_user.id,
        teacher_id=teacher_id,
        exam_field=exam_field,
        reason=reason
    )
    
    try:
        db.session.add(objection)
        db.session.commit()
        return jsonify({'success': True, 'message': 'تم إرسال طلب الاعتراض بنجاح. سيتم مراجعته قريباً.'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@student.route('/services')
def services():
    from models import DocumentRequest
    requests = DocumentRequest.query.filter_by(student_id=current_user.id).order_by(DocumentRequest.created_at.desc()).all()
    # Map technical terms to arabic display names
    doc_types = {
        'attestation': 'شهادة مدرسية',
        'notes': 'بيان النقط',
        'departure': 'شهادة المغادرة',
        'results': 'نسخة من النتائج الدراسية',
        'non_interruption': 'شهادة عدم الانقطاع عن الدراسة'
    }
    for req in requests:
        req.display_type = doc_types.get(req.document_type, req.document_type)
        
    return render_template('student/services.html', requests=requests)

@student.route('/request_document', methods=['POST'])
def request_document():
    from models import DocumentRequest
    doc_type = request.form.get('document_type')
    
    if doc_type not in ['attestation', 'notes', 'departure', 'results', 'non_interruption']:
        flash('نوع الوثيقة غير صالح.', 'error')
        return redirect(url_for('student.services'))
        
    existing = DocumentRequest.query.filter_by(student_id=current_user.id, document_type=doc_type, status='pending').first()
    if existing:
        flash('لديك بالفعل طلب قيد المعالجة من نفس النوع.', 'warning')
        return redirect(url_for('student.services'))
        
    new_request = DocumentRequest(
        student_id=current_user.id,
        document_type=doc_type
    )
    db.session.add(new_request)
    db.session.commit()
    
    flash('تم إرسال طلبك بنجاح. ستتم معالجته من قبل الإدارة قريباً.', 'success')
    return redirect(url_for('student.services'))

@student.route('/view_document/<int:req_id>')
def view_document(req_id):
    from models import DocumentRequest
    import os
    doc_req = DocumentRequest.query.get_or_404(req_id)
    
    if doc_req.student_id != current_user.id:
        flash('غير مصرح لك بعرض هذه الوثيقة.', 'error')
        return redirect(url_for('student.services'))
        
    if doc_req.status != 'completed':
        flash('الوثيقة ليست جاهزة بعد.', 'info')
        return redirect(url_for('student.services'))
        
    if doc_req.response_type == 'uploaded' and doc_req.file_path:
        return send_file(doc_req.file_path, as_attachment=False)
    elif doc_req.response_type == 'generated' and doc_req.generated_content:
        return render_template('student/view_generated_document.html', content=doc_req.generated_content)
        
    flash('تعذر العثور على محتوى الوثيقة.', 'error')
    return redirect(url_for('student.services'))

@student.route('/reports')
def reports():
    student_reports = DisciplinaryReport.query.filter_by(student_id=current_user.id).order_by(DisciplinaryReport.created_at.desc()).all()
    
    # Enrich with teacher names
    for rep in student_reports:
        teacher = Teacher.query.filter_by(user_id=rep.teacher_id).first()
        if teacher:
            rep.teacher_name = f"{teacher.first_name} {teacher.last_name}"
            rep.teacher_subject = teacher.subject
        else:
            rep.teacher_name = "مجهول"
            rep.teacher_subject = ""
            
    return render_template('student/reports.html', reports=student_reports)

