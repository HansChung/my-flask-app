"""
AI 建議功能路由
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from ai_advisor import AIAdvisor
from prediction_engine import PredictionEngine
from advanced_features import ProgressTracker, DepartmentComparator
import logging

logger = logging.getLogger(__name__)

ai_bp = Blueprint('ai', __name__, url_prefix='/ai')


@ai_bp.route('/api/admission_advice', methods=['POST'])
@login_required
def get_admission_advice():
    """
    獲取升學建議
    
    請求格式：
    {
        "student_score": 55.0,
        "exam_year_id": 1,
        "exam_type": "學測",
        "preferences": {
            "location": "台北",
            "interests": "資訊、工程"
        }
    }
    """
    try:
        data = request.json
        student_score = data.get('student_score')
        exam_year_id = data.get('exam_year_id')
        exam_type = data.get('exam_type', '學測')
        preferences = data.get('preferences', {})
        
        if not all([student_score, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        # 取得預測結果
        predictions = PredictionEngine.batch_predict(
            student_score=student_score,
            exam_type=exam_type,
            exam_year_id=exam_year_id,
            filters=preferences
        )
        
        # 取前10個結果
        top_predictions = sorted(predictions, key=lambda x: x.get('probability', 0), reverse=True)[:10]
        
        # 生成 AI 建議
        advice = AIAdvisor.generate_admission_advice(
            student_score, top_predictions, preferences
        )
        
        return jsonify({
            'success': True,
            'advice': advice,
            'predictions_count': len(top_predictions)
        }), 200
        
    except Exception as e:
        logger.error(f"生成升學建議失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@ai_bp.route('/api/improvement_advice', methods=['GET'])
@login_required
def get_improvement_advice():
    """
    獲取學習進步建議
    """
    try:
        exam_type = request.args.get('exam_type')
        
        # 取得進步追蹤資料
        progress_data = ProgressTracker.track_student_progress(
            current_user.id, exam_type
        )
        
        if 'error' in progress_data:
            return jsonify({'error': progress_data['error']}), 404
        
        # 生成 AI 建議
        advice = AIAdvisor.generate_improvement_advice(progress_data)
        
        return jsonify({
            'success': True,
            'advice': advice,
            'progress_data': progress_data
        }), 200
        
    except Exception as e:
        logger.error(f"生成學習建議失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@ai_bp.route('/api/volunteer_strategy', methods=['POST'])
@login_required
def get_volunteer_strategy():
    """
    獲取志願選填策略
    
    請求格式：
    {
        "student_score": 55.0,
        "department_ids": [1, 2, 3],
        "exam_year_id": 1
    }
    """
    try:
        data = request.json
        student_score = data.get('student_score')
        department_ids = data.get('department_ids', [])
        exam_year_id = data.get('exam_year_id')
        
        if not all([student_score, department_ids, exam_year_id]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        # 取得比較資料
        comparison_data = DepartmentComparator.compare_with_student_score(
            department_ids, student_score, exam_year_id
        )
        
        if 'error' in comparison_data:
            return jsonify({'error': comparison_data['error']}), 404
        
        # 生成 AI 建議
        advice = AIAdvisor.generate_volunteer_strategy(student_score, comparison_data)
        
        return jsonify({
            'success': True,
            'advice': advice,
            'comparison_data': comparison_data
        }), 200
        
    except Exception as e:
        logger.error(f"生成策略失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
