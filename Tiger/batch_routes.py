"""
批量操作路由
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from batch_operations import BatchOperations
import logging

logger = logging.getLogger(__name__)

batch_bp = Blueprint('batch', __name__, url_prefix='/batch')


def check_admin():
    """檢查是否為管理員"""
    return current_user.is_authenticated


@batch_bp.route('/api/departments/update', methods=['POST'])
@login_required
def batch_update_departments():
    """
    批量更新系所
    
    請求格式：
    {
        "department_ids": [1, 2, 3],
        "updates": {
            "location": "台北",
            "is_active": true
        }
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        department_ids = data.get('department_ids', [])
        updates = data.get('updates', {})
        
        if not department_ids:
            return jsonify({'error': '請選擇要更新的系所'}), 400
        
        result = BatchOperations.batch_update_departments(department_ids, updates)
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"批量更新失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@batch_bp.route('/api/departments/delete', methods=['POST'])
@login_required
def batch_delete_departments():
    """
    批量刪除系所
    
    請求格式：
    {
        "department_ids": [1, 2, 3]
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        department_ids = data.get('department_ids', [])
        
        if not department_ids:
            return jsonify({'error': '請選擇要刪除的系所'}), 400
        
        result = BatchOperations.batch_delete_departments(department_ids)
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"批量刪除失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@batch_bp.route('/api/departments/toggle', methods=['POST'])
@login_required
def batch_toggle_departments():
    """
    批量啟用/停用系所
    
    請求格式：
    {
        "department_ids": [1, 2, 3],
        "is_active": true
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        department_ids = data.get('department_ids', [])
        is_active = data.get('is_active', True)
        
        if not department_ids:
            return jsonify({'error': '請選擇要操作的系所'}), 400
        
        result = BatchOperations.batch_toggle_departments(department_ids, is_active)
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"批量操作失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@batch_bp.route('/api/scores/delete', methods=['POST'])
@login_required
def batch_delete_scores():
    """
    批量刪除錄取分數
    
    請求格式：
    {
        "score_ids": [1, 2, 3]
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        score_ids = data.get('score_ids', [])
        
        if not score_ids:
            return jsonify({'error': '請選擇要刪除的錄取分數'}), 400
        
        result = BatchOperations.batch_delete_scores(score_ids)
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"批量刪除失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@batch_bp.route('/api/scores/update', methods=['POST'])
@login_required
def batch_update_scores():
    """
    批量更新錄取分數
    
    請求格式：
    {
        "score_ids": [1, 2, 3],
        "updates": {
            "admission_count": 50
        }
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        score_ids = data.get('score_ids', [])
        updates = data.get('updates', {})
        
        if not score_ids:
            return jsonify({'error': '請選擇要更新的錄取分數'}), 400
        
        result = BatchOperations.batch_update_scores(score_ids, updates)
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"批量更新失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
