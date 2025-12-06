"""
通知管理模組
"""
from models import db
from notification_models import Notification
from models.prediction_models import ExamYear
from typing import List, Dict
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class NotificationManager:
    """通知管理器"""
    
    @staticmethod
    def create_notification(user_id: int, type: str, title: str, message: str) -> Dict:
        """
        建立通知
        
        Args:
            user_id: 使用者 ID
            type: 通知類型
            title: 標題
            message: 訊息
            
        Returns:
            dict: 操作結果
        """
        try:
            notification = Notification(
                user_id=user_id,
                type=type,
                title=title,
                message=message,
                is_read=False
            )
            
            db.session.add(notification)
            db.session.commit()
            
            return {
                'success': True,
                'notification_id': notification.id
            }
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"建立通知失敗: {str(e)}")
            return {'error': str(e)}
    
    @staticmethod
    def notify_data_update(user_ids: List[int], exam_year: int, exam_type: str):
        """
        通知資料更新
        
        Args:
            user_ids: 使用者 ID 列表（如果為空，通知所有使用者）
            exam_year: 考試年度
            exam_type: 考試類型
        """
        title = f"{exam_year}年 {exam_type} 資料已更新"
        message = f"系統已更新 {exam_year}年 {exam_type} 的錄取分數資料，您可以查看最新的落點預測。"
        
        if not user_ids:
            # 通知所有使用者（簡化處理，實際應該查詢所有使用者）
            from models import User
            users = User.query.all()
            user_ids = [u.id for u in users]
        
        for user_id in user_ids:
            NotificationManager.create_notification(
                user_id, 'data_update', title, message
            )
    
    @staticmethod
    def notify_exam_reminder(user_id: int, exam_name: str, exam_date: datetime):
        """
        通知考試提醒
        
        Args:
            user_id: 使用者 ID
            exam_name: 考試名稱
            exam_date: 考試日期
        """
        days_until = (exam_date - datetime.now()).days
        
        if days_until < 0:
            return  # 考試已過
        
        title = f"考試提醒：{exam_name}"
        
        if days_until == 0:
            message = f"今天是 {exam_name} 的考試日，祝您考試順利！"
        elif days_until == 1:
            message = f"明天是 {exam_name}，請做好準備！"
        else:
            message = f"{exam_name} 將在 {days_until} 天後舉行，請開始準備。"
        
        NotificationManager.create_notification(
            user_id, 'exam_reminder', title, message
        )
    
    @staticmethod
    def get_user_notifications(user_id: int, unread_only: bool = False) -> List[Dict]:
        """
        取得使用者通知
        
        Args:
            user_id: 使用者 ID
            unread_only: 是否只取得未讀通知
            
        Returns:
            list: 通知列表
        """
        query = Notification.query.filter_by(user_id=user_id)
        
        if unread_only:
            query = query.filter_by(is_read=False)
        
        notifications = query.order_by(Notification.created_at.desc()).limit(50).all()
        
        return [{
            'id': n.id,
            'type': n.type,
            'title': n.title,
            'message': n.message,
            'is_read': n.is_read,
            'created_at': n.created_at.isoformat() if n.created_at else None
        } for n in notifications]
    
    @staticmethod
    def mark_as_read(notification_id: int, user_id: int) -> Dict:
        """
        標記通知為已讀
        
        Args:
            notification_id: 通知 ID
            user_id: 使用者 ID
            
        Returns:
            dict: 操作結果
        """
        try:
            notification = Notification.query.filter_by(
                id=notification_id,
                user_id=user_id
            ).first()
            
            if not notification:
                return {'error': '通知不存在'}
            
            notification.is_read = True
            db.session.commit()
            
            return {'success': True}
            
        except Exception as e:
            db.session.rollback()
            return {'error': str(e)}
    
    @staticmethod
    def mark_all_as_read(user_id: int) -> Dict:
        """
        標記所有通知為已讀
        
        Args:
            user_id: 使用者 ID
            
        Returns:
            dict: 操作結果
        """
        try:
            Notification.query.filter_by(
                user_id=user_id,
                is_read=False
            ).update({'is_read': True})
            
            db.session.commit()
            
            return {'success': True}
            
        except Exception as e:
            db.session.rollback()
            return {'error': str(e)}
    
    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """
        取得未讀通知數量
        
        Args:
            user_id: 使用者 ID
            
        Returns:
            int: 未讀數量
        """
        return Notification.query.filter_by(
            user_id=user_id,
            is_read=False
        ).count()
