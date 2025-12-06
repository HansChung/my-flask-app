"""
資料備份與還原管理模組
"""
import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)


class BackupManager:
    """備份管理器"""
    
    def __init__(self, db_path: str, backup_dir: str = 'backups'):
        """
        初始化備份管理器
        
        Args:
            db_path: 資料庫檔案路徑
            backup_dir: 備份目錄
        """
        self.db_path = db_path
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
    
    def create_backup(self, description: str = None) -> Dict:
        """
        建立備份
        
        Args:
            description: 備份描述（可選）
            
        Returns:
            dict: 備份結果
        """
        try:
            if not os.path.exists(self.db_path):
                return {'error': '資料庫檔案不存在'}
            
            # 產生備份檔名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f'backup_{timestamp}.db'
            backup_path = self.backup_dir / backup_filename
            
            # 複製資料庫檔案
            shutil.copy2(self.db_path, backup_path)
            
            # 建立備份資訊檔案
            info_filename = f'backup_{timestamp}.json'
            info_path = self.backup_dir / info_filename
            
            backup_info = {
                'filename': backup_filename,
                'timestamp': timestamp,
                'datetime': datetime.now().isoformat(),
                'description': description,
                'db_size': os.path.getsize(self.db_path),
                'backup_size': os.path.getsize(backup_path)
            }
            
            with open(info_path, 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, ensure_ascii=False, indent=2)
            
            return {
                'success': True,
                'backup_path': str(backup_path),
                'backup_filename': backup_filename,
                'info': backup_info
            }
            
        except Exception as e:
            logger.error(f"建立備份失敗: {str(e)}")
            return {'error': str(e)}
    
    def list_backups(self) -> List[Dict]:
        """
        列出所有備份
        
        Returns:
            list: 備份列表
        """
        backups = []
        
        try:
            for info_file in self.backup_dir.glob('backup_*.json'):
                with open(info_file, 'r', encoding='utf-8') as f:
                    info = json.load(f)
                    
                    # 檢查備份檔案是否存在
                    backup_file = self.backup_dir / info['filename']
                    if backup_file.exists():
                        info['exists'] = True
                        info['file_size'] = os.path.getsize(backup_file)
                    else:
                        info['exists'] = False
                    
                    backups.append(info)
            
            # 按時間排序（最新的在前）
            backups.sort(key=lambda x: x['timestamp'], reverse=True)
            
        except Exception as e:
            logger.error(f"列出備份失敗: {str(e)}")
        
        return backups
    
    def restore_backup(self, backup_filename: str) -> Dict:
        """
        還原備份
        
        Args:
            backup_filename: 備份檔案名稱
            
        Returns:
            dict: 還原結果
        """
        try:
            backup_path = self.backup_dir / backup_filename
            
            if not backup_path.exists():
                return {'error': '備份檔案不存在'}
            
            # 先備份現有資料庫（安全措施）
            if os.path.exists(self.db_path):
                current_backup = self.create_backup('還原前的自動備份')
                if 'error' in current_backup:
                    return {'error': f'無法建立當前資料庫備份: {current_backup["error"]}'}
            
            # 還原備份
            shutil.copy2(backup_path, self.db_path)
            
            return {
                'success': True,
                'message': '備份還原成功',
                'restored_from': backup_filename
            }
            
        except Exception as e:
            logger.error(f"還原備份失敗: {str(e)}")
            return {'error': str(e)}
    
    def delete_backup(self, backup_filename: str) -> Dict:
        """
        刪除備份
        
        Args:
            backup_filename: 備份檔案名稱
            
        Returns:
            dict: 刪除結果
        """
        try:
            backup_path = self.backup_dir / backup_filename
            
            if not backup_path.exists():
                return {'error': '備份檔案不存在'}
            
            # 刪除備份檔案和資訊檔案
            backup_path.unlink()
            
            # 刪除對應的資訊檔案
            timestamp = backup_filename.replace('backup_', '').replace('.db', '')
            info_file = self.backup_dir / f'backup_{timestamp}.json'
            if info_file.exists():
                info_file.unlink()
            
            return {'success': True, 'message': '備份已刪除'}
            
        except Exception as e:
            logger.error(f"刪除備份失敗: {str(e)}")
            return {'error': str(e)}
    
    def get_backup_info(self, backup_filename: str) -> Dict:
        """
        取得備份資訊
        
        Args:
            backup_filename: 備份檔案名稱
            
        Returns:
            dict: 備份資訊
        """
        try:
            timestamp = backup_filename.replace('backup_', '').replace('.db', '')
            info_file = self.backup_dir / f'backup_{timestamp}.json'
            
            if not info_file.exists():
                return {'error': '備份資訊檔案不存在'}
            
            with open(info_file, 'r', encoding='utf-8') as f:
                info = json.load(f)
            
            backup_path = self.backup_dir / backup_filename
            if backup_path.exists():
                info['file_size'] = os.path.getsize(backup_path)
                info['exists'] = True
            else:
                info['exists'] = False
            
            return info
            
        except Exception as e:
            logger.error(f"取得備份資訊失敗: {str(e)}")
            return {'error': str(e)}
