"""
同儕比較路由
"""
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from peer_comparison import PeerComparison
import logging

logger = logging.getLogger(__name__)

peer_bp = Blueprint('peer', __name__, url_prefix='/peer')


@peer_bp.route('/')
@login_required
def peer_index():
    """同儕比較頁面"""
    return render_template('advanced/peer_comparison.html')


@peer_bp.route('/api/statistics', methods=['GET'])
@login_required
def get_peer_statistics():
    """
    取得同儕統計資料
    
    參數：
    - exam_type: 考試類型（可選）
    - location: 地區（可選）
    """
    try:
        exam_type = request.args.get('exam_type')
        location = request.args.get('location')
        
        result = PeerComparison.get_peer_statistics(
            current_user.id, exam_type, location
        )
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"取得同儕統計失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@peer_bp.route('/api/subjects', methods=['GET'])
@login_required
def compare_subjects():
    """
    比較各科成績
    
    參數：
    - exam_type: 考試類型（可選）
    """
    try:
        exam_type = request.args.get('exam_type')
        
        result = PeerComparison.compare_subjects(current_user.id, exam_type)
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 404
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"比較各科失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
