"""
錄取結果驗證路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from verification import VerificationManager
from models.prediction_models import Department, ExamYear
import logging

logger = logging.getLogger(__name__)

verification_bp = Blueprint('verification', __name__, url_prefix='/verification')


@verification_bp.route('/')
@login_required
def verification_index():
    """錄取結果驗證頁面"""
    return render_template('advanced/verification.html')


@verification_bp.route('/api/submit', methods=['POST'])
@login_required
def submit_result():
    """
    提交錄取結果
    
    請求格式：
    {
        "department_id": 1,
        "exam_year_id": 1,
        "is_admitted": true,
        "actual_score": 55.5,  // 可選
        "notes": "備註"  // 可選
    }
    """
    try:
        data = request.json
        department_id = data.get('department_id')
        exam_year_id = data.get('exam_year_id')
        is_admitted = data.get('is_admitted')
        actual_score = data.get('actual_score')
        notes = data.get('notes')
        
        if not all([department_id, exam_year_id, is_admitted is not None]):
            return jsonify({'error': '缺少必要參數'}), 400
        
        result = VerificationManager.submit_result(
            student_id=current_user.id,
            department_id=department_id,
            exam_year_id=exam_year_id,
            is_admitted=is_admitted,
            actual_score=actual_score,
            notes=notes
        )
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 500
        
    except Exception as e:
        logger.error(f"提交結果失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@verification_bp.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    """取得驗證統計資料"""
    try:
        stats = VerificationManager.get_verification_stats()
        return jsonify({'success': True, 'data': stats}), 200
    except Exception as e:
        logger.error(f"取得統計失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@verification_bp.route('/api/my_results', methods=['GET'])
@login_required
def get_my_results():
    """取得我的驗證結果"""
    try:
        results = VerificationManager.get_student_results(current_user.id)
        return jsonify({'success': True, 'data': results}), 200
    except Exception as e:
        logger.error(f"取得結果失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
