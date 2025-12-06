"""
角色專屬路由
為不同角色提供專屬功能
"""
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from role_decorators import student_required, teacher_required, parent_required, admin_required
from models import db, User
from models.prediction_models import MockExamScore, StudentPrediction
import logging

logger = logging.getLogger(__name__)

role_bp = Blueprint('role', __name__, url_prefix='/role')


@role_bp.route('/dashboard')
@login_required
def role_dashboard():
    """根據角色導向專屬儀表板"""
    if current_user.is_admin():
        return redirect(url_for('admin.admin_dashboard'))
    elif current_user.is_teacher():
        return redirect(url_for('role.teacher_dashboard'))
    elif current_user.is_parent():
        return redirect(url_for('role.parent_dashboard'))
    else:
        return redirect(url_for('role.student_dashboard'))


@role_bp.route('/student')
@login_required
def student_dashboard():
    """學生儀表板"""
    if not current_user.is_student():
        flash('您沒有權限訪問此頁面', 'error')
        return redirect(url_for('role.role_dashboard'))
    
    # 取得學生的最新模擬考
    latest_exam = MockExamScore.query.filter_by(
        student_id=current_user.id
    ).order_by(MockExamScore.exam_date.desc()).first()
    
    # 取得預測記錄數
    prediction_count = StudentPrediction.query.filter_by(
        student_id=current_user.id
    ).count()
    
    stats = {
        'latest_exam': {
            'name': latest_exam.exam_name if latest_exam else None,
            'date': latest_exam.exam_date.isoformat() if latest_exam and latest_exam.exam_date else None,
            'score': latest_exam.total_score if latest_exam else None
        },
        'prediction_count': prediction_count
    }
    
    return render_template('role/student_dashboard.html', stats=stats)


@role_bp.route('/teacher')
@login_required
def teacher_dashboard():
    """老師儀表板"""
    if not (current_user.is_teacher() or current_user.is_admin()):
        flash('您沒有權限訪問此頁面', 'error')
        return redirect(url_for('role.role_dashboard'))
    
    # 取得所有學生的統計（簡化版，實際應該有關聯關係）
    total_students = User.query.filter_by(role='student').count()
    total_exams = MockExamScore.query.count()
    total_predictions = StudentPrediction.query.count()
    
    stats = {
        'total_students': total_students,
        'total_exams': total_exams,
        'total_predictions': total_predictions
    }
    
    return render_template('role/teacher_dashboard.html', stats=stats)


@role_bp.route('/parent')
@login_required
def parent_dashboard():
    """家長儀表板"""
    if not (current_user.is_parent() or current_user.is_admin()):
        flash('您沒有權限訪問此頁面', 'error')
        return redirect(url_for('role.role_dashboard'))
    
    # 取得關聯學生的資料
    student = None
    if current_user.parent_of_student_id:
        student = User.query.get(current_user.parent_of_student_id)
    
    # 取得學生的最新成績
    latest_exam = None
    if student:
        latest_exam = MockExamScore.query.filter_by(
            student_id=student.id
        ).order_by(MockExamScore.exam_date.desc()).first()
    
    stats = {
        'student': {
            'name': student.real_name if student else None,
            'username': student.username if student else None
        },
        'latest_exam': {
            'name': latest_exam.exam_name if latest_exam else None,
            'date': latest_exam.exam_date.isoformat() if latest_exam and latest_exam.exam_date else None,
            'score': latest_exam.total_score if latest_exam else None
        }
    }
    
    return render_template('role/parent_dashboard.html', stats=stats)


@role_bp.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    """管理者儀表板（重定向到管理介面）"""
    return redirect(url_for('admin.admin_dashboard'))


@role_bp.route('/api/update_role', methods=['POST'])
@login_required
@admin_required
def update_user_role():
    """
    更新使用者角色（僅管理者）
    
    請求格式：
    {
        "user_id": 1,
        "role": "teacher"
    }
    """
    try:
        data = request.json
        user_id = data.get('user_id')
        new_role = data.get('role')
        
        if new_role not in ['student', 'teacher', 'parent', 'admin']:
            return jsonify({'error': '無效的角色'}), 400
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': '使用者不存在'}), 404
        
        user.role = new_role
        db.session.commit()
        
        return jsonify({'success': True}), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"更新角色失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@role_bp.route('/api/link_parent', methods=['POST'])
@login_required
@admin_required
def link_parent_to_student():
    """
    連結家長與學生（僅管理者）
    
    請求格式：
    {
        "parent_id": 1,
        "student_id": 2
    }
    """
    try:
        data = request.json
        parent_id = data.get('parent_id')
        student_id = data.get('student_id')
        
        parent = User.query.get(parent_id)
        student = User.query.get(student_id)
        
        if not parent or not student:
            return jsonify({'error': '使用者不存在'}), 404
        
        if parent.role != 'parent':
            return jsonify({'error': '第一個使用者不是家長'}), 400
        
        if student.role != 'student':
            return jsonify({'error': '第二個使用者不是學生'}), 400
        
        parent.parent_of_student_id = student_id
        db.session.commit()
        
        return jsonify({'success': True}), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"連結失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
