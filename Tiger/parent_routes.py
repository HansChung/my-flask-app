"""
家長專屬功能路由
"""
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from role_decorators import parent_required
from models import db, User
from models.prediction_models import MockExamScore, StudentPrediction, Department
from advanced_features import ProgressTracker
import logging

logger = logging.getLogger(__name__)

parent_bp = Blueprint('parent', __name__, url_prefix='/parent')


@parent_bp.route('/progress')
@login_required
@parent_required
def view_student_progress():
    """查看學生進度頁面"""
    return render_template('role/parent_progress.html')


@parent_bp.route('/api/progress', methods=['GET'])
@login_required
@parent_required
def get_student_progress():
    """取得關聯學生的進度"""
    try:
        if not current_user.parent_of_student_id:
            return jsonify({'error': '尚未連結學生帳號'}), 404
        
        exam_type = request.args.get('exam_type')
        progress_data = ProgressTracker.track_student_progress(
            current_user.parent_of_student_id, exam_type
        )
        
        if 'error' in progress_data:
            return jsonify({'error': progress_data['error']}), 404
        
        return jsonify({'success': True, 'data': progress_data}), 200
        
    except Exception as e:
        logger.error(f"取得進度失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@parent_bp.route('/predictions')
@login_required
@parent_required
def view_student_predictions():
    """查看學生預測頁面"""
    return render_template('role/parent_predictions.html')


@parent_bp.route('/api/predictions', methods=['GET'])
@login_required
@parent_required
def get_student_predictions():
    """取得關聯學生的預測記錄"""
    try:
        if not current_user.parent_of_student_id:
            return jsonify({'error': '尚未連結學生帳號'}), 404
        
        predictions = StudentPrediction.query.filter_by(
            student_id=current_user.parent_of_student_id
        ).join(Department).order_by(StudentPrediction.created_at.desc()).limit(50).all()
        
        results = []
        for pred in predictions:
            results.append({
                'id': pred.id,
                'department_name': pred.department.university_name + ' ' + pred.department.department_name,
                'prediction_type': pred.prediction_type,
                'probability': pred.probability,
                'created_at': pred.created_at.isoformat() if pred.created_at else None
            })
        
        return jsonify({'success': True, 'data': results}), 200
        
    except Exception as e:
        logger.error(f"取得預測失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@parent_bp.route('/goals')
@login_required
@parent_required
def view_student_goals():
    """查看學生目標頁面"""
    return render_template('role/parent_goals.html')


@parent_bp.route('/communication')
@login_required
@parent_required
def communication():
    """與老師溝通頁面"""
    return render_template('role/parent_communication.html')
