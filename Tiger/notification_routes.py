"""
通知系統路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from notification_manager import NotificationManager
import logging

logger = logging.getLogger(__name__)

notification_bp = Blueprint('notification', __name__, url_prefix='/notification')


@notification_bp.route('/')
@login_required
def notification_index():
    """通知頁面"""
    return render_template('advanced/notifications.html')


@notification_bp.route('/api/list', methods=['GET'])
@login_required
def get_notifications():
    """
    取得通知列表
    
    參數：
    - unread_only: 是否只取得未讀通知（true/false）
    """
    try:
        unread_only = request.args.get('unread_only', 'false').lower() == 'true'
        
        notifications = NotificationManager.get_user_notifications(
            current_user.id, unread_only
        )
        
        return jsonify({
            'success': True,
            'data': notifications,
            'unread_count': NotificationManager.get_unread_count(current_user.id)
        }), 200
        
    except Exception as e:
        logger.error(f"取得通知失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@notification_bp.route('/api/read/<int:notification_id>', methods=['POST'])
@login_required
def mark_as_read(notification_id):
    """標記通知為已讀"""
    try:
        result = NotificationManager.mark_as_read(notification_id, current_user.id)
        
        if 'error' in result:
            return jsonify(result), 404
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"標記已讀失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@notification_bp.route('/api/read_all', methods=['POST'])
@login_required
def mark_all_as_read():
    """標記所有通知為已讀"""
    try:
        result = NotificationManager.mark_all_as_read(current_user.id)
        
        if 'error' in result:
            return jsonify(result), 500
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"標記全部已讀失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@notification_bp.route('/api/unread_count', methods=['GET'])
@login_required
def get_unread_count():
    """取得未讀通知數量"""
    try:
        count = NotificationManager.get_unread_count(current_user.id)
        return jsonify({'success': True, 'count': count}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
