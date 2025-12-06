"""
目標設定路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from goal_setting import GoalSetting
import logging

logger = logging.getLogger(__name__)

goal_bp = Blueprint('goal', __name__, url_prefix='/goal')


@goal_bp.route('/')
@login_required
def goal_index():
    """目標設定頁面"""
    return render_template('advanced/goal_setting.html')


@goal_bp.route('/api/set', methods=['POST'])
@login_required
def set_goal():
    """
    設定目標
    
    請求格式：
    {
        "department_id": 1,
        "exam_year_id": 1,
        "target_percentile": 50.0
    }
    """
    try:
        data = request.json
        department_id = data.get('department_id')
        exam_year_id = data.get('exam_year_id')
        target_percentile = data.get('target_percentile', 50.0)
        
        if not all([department_id, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        result = GoalSetting.set_goal(
            current_user.id, department_id, exam_year_id, target_percentile
        )
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"設定目標失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@goal_bp.route('/api/calculate_improvement', methods=['POST'])
@login_required
def calculate_improvement():
    """
    計算需要的進步幅度
    
    請求格式：
    {
        "current_score": 50.0,
        "target_score": 55.0,
        "days_until_exam": 60
    }
    """
    try:
        data = request.json
        current_score = data.get('current_score')
        target_score = data.get('target_score')
        days_until_exam = data.get('days_until_exam')
        
        if not all([current_score is not None, target_score is not None, days_until_exam]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        result = GoalSetting.calculate_required_improvement(
            current_score, target_score, days_until_exam
        )
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"計算進步失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@goal_bp.route('/api/recommend', methods=['POST'])
@login_required
def get_recommendations():
    """
    取得推薦目標系所
    
    請求格式：
    {
        "student_score": 55.0,
        "exam_type": "學測",
        "exam_year_id": 1,
        "preference": {}  // 可選
    }
    """
    try:
        data = request.json
        student_score = data.get('student_score')
        exam_type = data.get('exam_type', '學測')
        exam_year_id = data.get('exam_year_id')
        preference = data.get('preference', {})
        
        if not all([student_score, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        result = GoalSetting.get_recommended_departments(
            student_score, exam_type, exam_year_id, preference
        )
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"取得推薦失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
