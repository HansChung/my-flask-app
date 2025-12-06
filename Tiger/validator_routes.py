"""
資料驗證路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from data_validator import DataValidator
import logging

logger = logging.getLogger(__name__)

validator_bp = Blueprint('validator', __name__, url_prefix='/validator')


def check_admin():
    """檢查是否為管理員"""
    return current_user.is_authenticated


@validator_bp.route('/')
@login_required
def validator_index():
    """資料驗證頁面"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    return render_template('admin/validator.html')


@validator_bp.route('/api/validate', methods=['GET'])
@login_required
def validate_data():
    """執行資料驗證"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        results = DataValidator.validate_all()
        return jsonify({'success': True, 'data': results}), 200
    except Exception as e:
        logger.error(f"驗證失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@validator_bp.route('/api/missing_data', methods=['GET'])
@login_required
def find_missing_data():
    """找出缺失的資料"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        exam_year_id = request.args.get('exam_year_id', type=int)
        
        if not exam_year_id:
            return jsonify({'error': '請提供 exam_year_id'}), 400
        
        results = DataValidator.find_missing_data(exam_year_id)
        
        if 'error' in results:
            return jsonify({'error': results['error']}), 404
        
        return jsonify({'success': True, 'data': results}), 200
    except Exception as e:
        logger.error(f"查找缺失資料失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@validator_bp.route('/api/consistency', methods=['GET'])
@login_required
def check_consistency():
    """檢查資料一致性"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        results = DataValidator.check_data_consistency()
        return jsonify({'success': True, 'data': results}), 200
    except Exception as e:
        logger.error(f"檢查一致性失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
