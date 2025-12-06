"""
批量操作模組
提供批量編輯、刪除、啟用/停用等功能
"""
from models import db
from models.prediction_models import Department, AdmissionScore
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class BatchOperations:
    """批量操作器"""
    
    @staticmethod
    def batch_update_departments(department_ids: List[int], updates: Dict) -> Dict:
        """
        批量更新系所
        
        Args:
            department_ids: 系所 ID 列表
            updates: 要更新的欄位
            
        Returns:
            dict: 操作結果
        """
        updated_count = 0
        error_count = 0
        errors = []
        
        for dept_id in department_ids:
            try:
                department = Department.query.get(dept_id)
                if not department:
                    error_count += 1
                    errors.append(f"系所 ID {dept_id} 不存在")
                    continue
                
                # 更新欄位
                if 'location' in updates:
                    department.location = updates['location']
                if 'group_type' in updates:
                    department.group_type = updates['group_type']
                if 'is_active' in updates:
                    department.is_active = updates['is_active']
                
                updated_count += 1
                
            except Exception as e:
                error_count += 1
                errors.append(f"系所 ID {dept_id}: {str(e)}")
                continue
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'error': f'提交失敗: {str(e)}',
                'updated': 0,
                'errors': len(department_ids)
            }
        
        return {
            'success': True,
            'updated': updated_count,
            'errors': error_count,
            'error_messages': errors
        }
    
    @staticmethod
    def batch_delete_departments(department_ids: List[int]) -> Dict:
        """
        批量刪除系所
        
        Args:
            department_ids: 系所 ID 列表
            
        Returns:
            dict: 操作結果
        """
        deleted_count = 0
        error_count = 0
        errors = []
        
        for dept_id in department_ids:
            try:
                department = Department.query.get(dept_id)
                if not department:
                    error_count += 1
                    errors.append(f"系所 ID {dept_id} 不存在")
                    continue
                
                # 檢查是否有關聯的錄取分數
                scores_count = AdmissionScore.query.filter_by(department_id=dept_id).count()
                if scores_count > 0:
                    error_count += 1
                    errors.append(f"系所 ID {dept_id} 有 {scores_count} 筆關聯的錄取分數，無法刪除")
                    continue
                
                db.session.delete(department)
                deleted_count += 1
                
            except Exception as e:
                error_count += 1
                errors.append(f"系所 ID {dept_id}: {str(e)}")
                continue
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'error': f'提交失敗: {str(e)}',
                'deleted': 0,
                'errors': len(department_ids)
            }
        
        return {
            'success': True,
            'deleted': deleted_count,
            'errors': error_count,
            'error_messages': errors
        }
    
    @staticmethod
    def batch_toggle_departments(department_ids: List[int], is_active: bool) -> Dict:
        """
        批量啟用/停用系所
        
        Args:
            department_ids: 系所 ID 列表
            is_active: True 為啟用，False 為停用
            
        Returns:
            dict: 操作結果
        """
        return BatchOperations.batch_update_departments(
            department_ids, {'is_active': is_active}
        )
    
    @staticmethod
    def batch_delete_scores(score_ids: List[int]) -> Dict:
        """
        批量刪除錄取分數
        
        Args:
            score_ids: 錄取分數 ID 列表
            
        Returns:
            dict: 操作結果
        """
        deleted_count = 0
        error_count = 0
        errors = []
        
        for score_id in score_ids:
            try:
                score = AdmissionScore.query.get(score_id)
                if not score:
                    error_count += 1
                    errors.append(f"錄取分數 ID {score_id} 不存在")
                    continue
                
                db.session.delete(score)
                deleted_count += 1
                
            except Exception as e:
                error_count += 1
                errors.append(f"錄取分數 ID {score_id}: {str(e)}")
                continue
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'error': f'提交失敗: {str(e)}',
                'deleted': 0,
                'errors': len(score_ids)
            }
        
        return {
            'success': True,
            'deleted': deleted_count,
            'errors': error_count,
            'error_messages': errors
        }
    
    @staticmethod
    def batch_update_scores(score_ids: List[int], updates: Dict) -> Dict:
        """
        批量更新錄取分數
        
        Args:
            score_ids: 錄取分數 ID 列表
            updates: 要更新的欄位
            
        Returns:
            dict: 操作結果
        """
        updated_count = 0
        error_count = 0
        errors = []
        
        for score_id in score_ids:
            try:
                score = AdmissionScore.query.get(score_id)
                if not score:
                    error_count += 1
                    errors.append(f"錄取分數 ID {score_id} 不存在")
                    continue
                
                # 更新欄位
                for key, value in updates.items():
                    if hasattr(score, key):
                        setattr(score, key, value)
                
                updated_count += 1
                
            except Exception as e:
                error_count += 1
                errors.append(f"錄取分數 ID {score_id}: {str(e)}")
                continue
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'error': f'提交失敗: {str(e)}',
                'updated': 0,
                'errors': len(score_ids)
            }
        
        return {
            'success': True,
            'updated': updated_count,
            'errors': error_count,
            'error_messages': errors
        }
