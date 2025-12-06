"""
多模擬考分析路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from multi_exam_analyzer import MultiExamAnalyzer
import logging

logger = logging.getLogger(__name__)

multi_exam_bp = Blueprint('multi_exam', __name__, url_prefix='/multi_exam')


@multi_exam_bp.route('/')
@login_required
def multi_exam_index():
    """多模擬考分析頁面"""
    return render_template('advanced/multi_exam.html')


@multi_exam_bp.route('/api/analyze', methods=['GET'])
@login_required
def analyze_multiple_exams():
    """
    分析多次模擬考
    
    參數：
    - exam_type: 考試類型（可選）
    - method: 分析方法（weighted_average, trend, best_score）
    """
    try:
        exam_type = request.args.get('exam_type')
        method = request.args.get('method', 'weighted_average')
        
        result = MultiExamAnalyzer.analyze_multiple_exams(
            current_user.id, exam_type, method
        )
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"分析失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@multi_exam_bp.route('/api/predict', methods=['POST'])
@login_required
def predict_with_multiple_exams():
    """
    使用多次模擬考進行預測
    
    請求格式：
    {
        "exam_type": "學測",
        "exam_year_id": 1,
        "method": "weighted_average"
    }
    """
    try:
        data = request.json
        exam_type = data.get('exam_type', '學測')
        exam_year_id = data.get('exam_year_id')
        method = data.get('method', 'weighted_average')
        
        if not exam_year_id:
            return jsonify({'error': '缺少必要參數'}), 400
        
        result = MultiExamAnalyzer.predict_with_multiple_exams(
            current_user.id, exam_type, exam_year_id, method
        )
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"預測失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
