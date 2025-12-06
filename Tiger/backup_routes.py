"""
資料備份與還原路由
"""
from flask import Blueprint, request, jsonify, render_template, send_file
from flask_login import login_required, current_user
from backup_manager import BackupManager
from app import create_app
import os
import logging

logger = logging.getLogger(__name__)

backup_bp = Blueprint('backup', __name__, url_prefix='/backup')


def check_admin():
    """檢查是否為管理員"""
    return current_user.is_authenticated


@backup_bp.route('/')
@login_required
def backup_index():
    """備份管理頁面"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    return render_template('admin/backup.html')


@backup_bp.route('/api/create', methods=['POST'])
@login_required
def create_backup():
    """
    建立備份
    
    請求格式：
    {
        "description": "備份描述"  // 可選
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        app = create_app()
        with app.app_context():
            # 取得資料庫路徑
            db_path = app.config.get('SQLALCHEMY_DATABASE_URI', '').replace('sqlite:///', '')
            if not db_path:
                db_path = 'instance/your_database.db'
            
            manager = BackupManager(db_path)
            
            data = request.json or {}
            description = data.get('description')
            
            result = manager.create_backup(description)
            
            if 'error' in result:
                return jsonify(result), 500
            
            return jsonify({'success': True, 'data': result}), 200
            
    except Exception as e:
        logger.error(f"建立備份失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@backup_bp.route('/api/list', methods=['GET'])
@login_required
def list_backups():
    """列出所有備份"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        app = create_app()
        with app.app_context():
            db_path = app.config.get('SQLALCHEMY_DATABASE_URI', '').replace('sqlite:///', '')
            if not db_path:
                db_path = 'instance/your_database.db'
            
            manager = BackupManager(db_path)
            backups = manager.list_backups()
            
            return jsonify({'success': True, 'data': backups}), 200
            
    except Exception as e:
        logger.error(f"列出備份失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@backup_bp.route('/api/restore', methods=['POST'])
@login_required
def restore_backup():
    """
    還原備份
    
    請求格式：
    {
        "backup_filename": "backup_20240101_120000.db"
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        backup_filename = data.get('backup_filename')
        
        if not backup_filename:
            return jsonify({'error': '請提供備份檔案名稱'}), 400
        
        app = create_app()
        with app.app_context():
            db_path = app.config.get('SQLALCHEMY_DATABASE_URI', '').replace('sqlite:///', '')
            if not db_path:
                db_path = 'instance/your_database.db'
            
            manager = BackupManager(db_path)
            result = manager.restore_backup(backup_filename)
            
            if 'error' in result:
                return jsonify(result), 500
            
            return jsonify({'success': True, 'data': result}), 200
            
    except Exception as e:
        logger.error(f"還原備份失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@backup_bp.route('/api/delete', methods=['POST'])
@login_required
def delete_backup():
    """
    刪除備份
    
    請求格式：
    {
        "backup_filename": "backup_20240101_120000.db"
    }
    """
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        data = request.json
        backup_filename = data.get('backup_filename')
        
        if not backup_filename:
            return jsonify({'error': '請提供備份檔案名稱'}), 400
        
        app = create_app()
        with app.app_context():
            db_path = app.config.get('SQLALCHEMY_DATABASE_URI', '').replace('sqlite:///', '')
            if not db_path:
                db_path = 'instance/your_database.db'
            
            manager = BackupManager(db_path)
            result = manager.delete_backup(backup_filename)
            
            if 'error' in result:
                return jsonify(result), 500
            
            return jsonify({'success': True, 'data': result}), 200
            
    except Exception as e:
        logger.error(f"刪除備份失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500


@backup_bp.route('/api/download/<filename>', methods=['GET'])
@login_required
def download_backup(filename):
    """下載備份檔案"""
    if not check_admin():
        return jsonify({'error': '無權限'}), 403
    
    try:
        app = create_app()
        with app.app_context():
            db_path = app.config.get('SQLALCHEMY_DATABASE_URI', '').replace('sqlite:///', '')
            if not db_path:
                db_path = 'instance/your_database.db'
            
            manager = BackupManager(db_path)
            backup_path = manager.backup_dir / filename
            
            if not backup_path.exists():
                return jsonify({'error': '備份檔案不存在'}), 404
            
            return send_file(
                str(backup_path),
                mimetype='application/x-sqlite3',
                as_attachment=True,
                download_name=filename
            )
            
    except Exception as e:
        logger.error(f"下載備份失敗: {str(e)}")
        return jsonify({'error': str(e)}), 500
