"""
老師專屬功能路由
"""
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from role_decorators import teacher_required
from models import db, User
from models.prediction_models import MockExamScore, StudentPrediction
from advanced_features import ProgressTracker
import logging

logger = logging.getLogger(__name__)

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')


@teacher_bp.route('/students')
@login_required
@teacher_required
def student_management():
    """學生管理頁面"""
    return render_template('role/teacher_students.html')


@teacher_bp.route('/api/students', methods=['GET'])
@login_required
@teacher_required
def get_students():
    """
    取得學生列表
    
    參數：
    - page: 頁碼
    - per_page: 每頁數量
    - search: 搜尋關鍵字
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '')
        
        query = User.query.filter_by(role='student')
        
        if search:
            query = query.filter(
                (User.username.contains(search)) |
                (User.real_name.contains(search)) |
                (User.student_id.contains(search))
            )
        
        students = query.paginate(page=page, per_page=per_page, error_out=False)
        
        results = []
        for student in students.items:
            # 取得最新模擬考
            latest_exam = MockExamScore.query.filter_by(
                student_id=student.id
            ).order_by(MockExamScore.exam_date.desc()).first()
            
            results.append({
                'id': student.id,
                'username': student.username,
                'real_name': student.real_name,
                'student_id': student.student_id,
                'email': student.email,
                'latest_exam_score': latest_exam.total_score if latest_exam else None,
                'latest_exam_date': latest_exam.exam_date.isoformat() if latest_exam and latest_exam.exam_date else None
            })
        
        return jsonify({
            'success': True,
            'students': results,
            'total': students.total,
            'page': page,
            'pages': students.pages
        }), 200
        
    except Exception as e:
        logger.error(f"取得學生列表失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/statistics')
@login_required
@teacher_required
def class_statistics():
    """班級統計頁面"""
    return render_template('role/teacher_statistics.html')


@teacher_bp.route('/api/statistics', methods=['GET'])
@login_required
@teacher_required
def get_class_statistics():
    """取得班級統計資料"""
    try:
        # 取得所有學生的模擬考成績
        students = User.query.filter_by(role='student').all()
        
        all_scores = []
        subject_scores = {
            'chinese': [],
            'english': [],
            'math': [],
            'social': [],
            'science': []
        }
        
        for student in students:
            latest_exam = MockExamScore.query.filter_by(
                student_id=student.id
            ).order_by(MockExamScore.exam_date.desc()).first()
            
            if latest_exam and latest_exam.total_score:
                all_scores.append(latest_exam.total_score)
                
                if latest_exam.chinese_score:
                    subject_scores['chinese'].append(latest_exam.chinese_score)
                if latest_exam.english_score:
                    subject_scores['english'].append(latest_exam.english_score)
                if latest_exam.math_score:
                    subject_scores['math'].append(latest_exam.math_score)
                if latest_exam.social_score:
                    subject_scores['social'].append(latest_exam.social_score)
                if latest_exam.science_score:
                    subject_scores['science'].append(latest_exam.science_score)
        
        import numpy as np
        
        stats = {
            'total_students': len(students),
            'students_with_scores': len(all_scores),
            'overall': {
                'mean': float(np.mean(all_scores)) if all_scores else 0,
                'median': float(np.median(all_scores)) if all_scores else 0,
                'std': float(np.std(all_scores)) if all_scores else 0,
                'min': float(np.min(all_scores)) if all_scores else 0,
                'max': float(np.max(all_scores)) if all_scores else 0
            },
            'subjects': {}
        }
        
        subject_names = {
            'chinese': '國文',
            'english': '英文',
            'math': '數學',
            'social': '社會',
            'science': '自然'
        }
        
        for key, name in subject_names.items():
            scores = subject_scores[key]
            if scores:
                stats['subjects'][key] = {
                    'name': name,
                    'mean': float(np.mean(scores)),
                    'median': float(np.median(scores)),
                    'std': float(np.std(scores))
                }
        
        return jsonify({'success': True, 'data': stats}), 200
        
    except Exception as e:
        logger.error(f"取得統計失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/progress')
@login_required
@teacher_required
def progress_monitoring():
    """進度監控頁面"""
    return render_template('role/teacher_progress.html')


@teacher_bp.route('/api/student/<int:student_id>/progress', methods=['GET'])
@login_required
@teacher_required
def get_student_progress(student_id):
    """取得特定學生的進度"""
    try:
        exam_type = request.args.get('exam_type')
        progress_data = ProgressTracker.track_student_progress(student_id, exam_type)
        
        if 'error' in progress_data:
            return jsonify({'error': progress_data['error']}), 404
        
        return jsonify({'success': True, 'data': progress_data}), 200
        
    except Exception as e:
        logger.error(f"取得進度失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@teacher_bp.route('/report')
@login_required
@teacher_required
def generate_report():
    """生成報告頁面"""
    return render_template('role/teacher_report.html')


@teacher_bp.route('/api/generate_class_report', methods=['POST'])
@login_required
@teacher_required
def generate_class_report():
    """生成班級報告"""
    try:
        data = request.json
        exam_type = data.get('exam_type', '學測')
        
        # 取得所有學生的資料
        students = User.query.filter_by(role='student').all()
        
        report_data = {
            'exam_type': exam_type,
            'total_students': len(students),
            'students': []
        }
        
        for student in students:
            latest_exam = MockExamScore.query.filter_by(
                student_id=student.id,
                exam_type=exam_type
            ).order_by(MockExamScore.exam_date.desc()).first()
            
            if latest_exam:
                report_data['students'].append({
                    'name': student.real_name or student.username,
                    'student_id': student.student_id,
                    'exam_name': latest_exam.exam_name,
                    'exam_date': latest_exam.exam_date.isoformat() if latest_exam.exam_date else None,
                    'total_score': latest_exam.total_score,
                    'chinese_score': latest_exam.chinese_score,
                    'english_score': latest_exam.english_score,
                    'math_score': latest_exam.math_score
                })
        
        return jsonify({'success': True, 'data': report_data}), 200
        
    except Exception as e:
        logger.error(f"生成報告失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
