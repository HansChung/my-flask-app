# -*- coding: utf-8 -*-
"""
老師路由
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import pandas as pd
from io import BytesIO
from app import db
from app.models.user import User, Class, UserRole
from app.models.score import StudentScore
from app.models.prediction import Prediction
from app.services.pdf_generator import PDFGenerator

teacher_bp = Blueprint('teacher', __name__)


def teacher_required(f):
    """老師權限裝飾器"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_teacher():
            flash('需要老師權限', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


@teacher_bp.route('/dashboard')
@login_required
@teacher_required
def dashboard():
    """老師儀表板"""
    # 取得管理的班級
    classes = current_user.managed_classes.all()
    
    # 統計資料
    total_students = sum(c.students.count() for c in classes)
    recent_predictions = Prediction.query.join(User).filter(
        User.classes.any(Class.teacher_id == current_user.id)
    ).order_by(Prediction.created_at.desc()).limit(10).all()
    
    return render_template('teacher/dashboard.html',
                          classes=classes,
                          total_students=total_students,
                          recent_predictions=recent_predictions)


@teacher_bp.route('/classes')
@login_required
@teacher_required
def classes():
    """班級列表"""
    all_classes = current_user.managed_classes.order_by(
        Class.school_year.desc(), Class.name
    ).all()
    
    return render_template('teacher/classes.html', classes=all_classes)


@teacher_bp.route('/classes/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_class():
    """新增班級"""
    if request.method == 'POST':
        name = request.form.get('name')
        grade = request.form.get('grade')
        school_year = request.form.get('school_year')
        
        new_class = Class(
            name=name,
            grade=int(grade),
            school_year=int(school_year),
            teacher_id=current_user.id
        )
        
        db.session.add(new_class)
        db.session.commit()
        
        flash('班級已建立', 'success')
        return redirect(url_for('teacher.classes'))
    
    current_year = datetime.now().year - 1911  # 民國年
    return render_template('teacher/add_class.html', current_year=current_year)


@teacher_bp.route('/classes/<int:class_id>')
@login_required
@teacher_required
def view_class(class_id):
    """查看班級"""
    cls = Class.query.get_or_404(class_id)
    if cls.teacher_id != current_user.id and not current_user.is_admin():
        flash('無權限查看此班級', 'danger')
        return redirect(url_for('teacher.classes'))
    
    students = cls.students.all()
    
    return render_template('teacher/view_class.html', 
                          cls=cls, 
                          students=students)


@teacher_bp.route('/classes/<int:class_id>/add-student', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_student_to_class(class_id):
    """新增學生到班級"""
    cls = Class.query.get_or_404(class_id)
    if cls.teacher_id != current_user.id and not current_user.is_admin():
        flash('無權限操作此班級', 'danger')
        return redirect(url_for('teacher.classes'))
    
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        student = User.query.filter_by(
            student_id=student_id, 
            role=UserRole.STUDENT
        ).first()
        
        if not student:
            flash('找不到此學號的學生', 'danger')
            return redirect(url_for('teacher.add_student_to_class', class_id=class_id))
        
        if student in cls.students:
            flash('學生已在班級中', 'warning')
            return redirect(url_for('teacher.view_class', class_id=class_id))
        
        cls.students.append(student)
        db.session.commit()
        
        flash(f'已新增學生 {student.name}', 'success')
        return redirect(url_for('teacher.view_class', class_id=class_id))
    
    return render_template('teacher/add_student.html', cls=cls)


@teacher_bp.route('/classes/<int:class_id>/import', methods=['GET', 'POST'])
@login_required
@teacher_required
def import_students(class_id):
    """批次匯入學生"""
    cls = Class.query.get_or_404(class_id)
    if cls.teacher_id != current_user.id and not current_user.is_admin():
        flash('無權限操作此班級', 'danger')
        return redirect(url_for('teacher.classes'))
    
    if request.method == 'POST':
        file = request.files.get('file')
        if not file:
            flash('請選擇檔案', 'danger')
            return redirect(url_for('teacher.import_students', class_id=class_id))
        
        try:
            # 讀取 Excel 或 CSV
            if file.filename.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            imported = 0
            for _, row in df.iterrows():
                student = User.query.filter_by(
                    student_id=str(row.get('student_id', row.get('學號', ''))),
                    role=UserRole.STUDENT
                ).first()
                
                if student and student not in cls.students:
                    cls.students.append(student)
                    imported += 1
            
            db.session.commit()
            flash(f'已匯入 {imported} 位學生', 'success')
        except Exception as e:
            flash(f'匯入失敗：{str(e)}', 'danger')
        
        return redirect(url_for('teacher.view_class', class_id=class_id))
    
    return render_template('teacher/import_students.html', cls=cls)


@teacher_bp.route('/classes/<int:class_id>/remove-student/<int:student_id>', methods=['POST'])
@login_required
@teacher_required
def remove_student(class_id, student_id):
    """從班級移除學生"""
    cls = Class.query.get_or_404(class_id)
    if cls.teacher_id != current_user.id and not current_user.is_admin():
        flash('無權限操作此班級', 'danger')
        return redirect(url_for('teacher.classes'))
    
    student = User.query.get_or_404(student_id)
    if student in cls.students:
        cls.students.remove(student)
        db.session.commit()
        flash(f'已移除學生 {student.name}', 'success')
    
    return redirect(url_for('teacher.view_class', class_id=class_id))


@teacher_bp.route('/classes/<int:class_id>/predictions')
@login_required
@teacher_required
def class_predictions(class_id):
    """班級預測結果"""
    cls = Class.query.get_or_404(class_id)
    if cls.teacher_id != current_user.id and not current_user.is_admin():
        flash('無權限查看此班級', 'danger')
        return redirect(url_for('teacher.classes'))
    
    # 取得班級所有學生的預測
    student_ids = [s.id for s in cls.students]
    predictions = Prediction.query.filter(
        Prediction.student_id.in_(student_ids)
    ).order_by(Prediction.created_at.desc()).all()
    
    return render_template('teacher/class_predictions.html',
                          cls=cls,
                          predictions=predictions)


@teacher_bp.route('/classes/<int:class_id>/export-report')
@login_required
@teacher_required
def export_class_report(class_id):
    """匯出班級報告"""
    cls = Class.query.get_or_404(class_id)
    if cls.teacher_id != current_user.id and not current_user.is_admin():
        flash('無權限操作此班級', 'danger')
        return redirect(url_for('teacher.classes'))
    
    pdf_generator = PDFGenerator()
    pdf_content = pdf_generator.generate_class_report(cls)
    
    from flask import Response
    return Response(
        pdf_content,
        mimetype='application/pdf',
        headers={
            'Content-Disposition': f'attachment; filename=class_report_{cls.name}.pdf'
        }
    )


@teacher_bp.route('/student/<int:student_id>')
@login_required
@teacher_required
def view_student(student_id):
    """查看學生詳情"""
    student = User.query.get_or_404(student_id)
    
    # 確認是否為自己班級的學生
    is_my_student = any(
        cls.teacher_id == current_user.id 
        for cls in student.classes
    )
    
    if not is_my_student and not current_user.is_admin():
        flash('無權限查看此學生', 'danger')
        return redirect(url_for('teacher.dashboard'))
    
    scores = student.scores.order_by(StudentScore.created_at.desc()).all()
    predictions = student.predictions.order_by(Prediction.created_at.desc()).all()
    
    return render_template('teacher/view_student.html',
                          student=student,
                          scores=scores,
                          predictions=predictions)

