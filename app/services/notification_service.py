"""
Сервис уведомлений
"""
from datetime import datetime, date, timedelta
from flask import current_app, url_for

from app import db
from app.models.notification import Notification, NotificationType, NotificationPriority
from app.models.user import User, UserRole
from app.models.vehicle import Vehicle
from app.models.maintenance import Maintenance


class NotificationService:
    """Сервис для работы с уведомлениями"""
    
    @staticmethod
    def create_notification(user_id, notification_type, title, message, 
                           vehicle_id=None, maintenance_id=None, link=None,
                           priority=NotificationPriority.NORMAL):
        """Создание уведомления"""
        notification = Notification(
            user_id=user_id,
            notification_type=notification_type,
            priority=priority,
            title=title,
            message=message,
            vehicle_id=vehicle_id,
            maintenance_id=maintenance_id,
            link=link
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    
    @staticmethod
    def get_user_notifications(user_id, unread_only=False, limit=50):
        """Получение уведомлений пользователя"""
        query = Notification.query.filter_by(user_id=user_id)
        
        if unread_only:
            query = query.filter_by(is_read=False)
        
        return query.order_by(Notification.created_at.desc()).limit(limit).all()
    
    @staticmethod
    def get_unread_count(user_id):
        """Количество непрочитанных уведомлений"""
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()
    
    @staticmethod
    def mark_as_read(notification_id, user_id):
        """Отметить уведомление как прочитанное"""
        notification = Notification.query.filter_by(
            id=notification_id, 
            user_id=user_id
        ).first()
        
        if notification:
            notification.mark_as_read()
            return True
        return False
    
    @staticmethod
    def mark_all_as_read(user_id):
        """Отметить все уведомления как прочитанные"""
        Notification.query.filter_by(
            user_id=user_id, 
            is_read=False
        ).update({
            'is_read': True,
            'read_at': datetime.utcnow()
        })
        db.session.commit()
    
    @staticmethod
    def delete_old_notifications(days=30):
        """Удаление старых прочитанных уведомлений"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        Notification.query.filter(
            Notification.is_read == True,
            Notification.created_at < cutoff_date
        ).delete()
        db.session.commit()
    
    @staticmethod
    def notify_maintenance_due(vehicle, users=None):
        """Уведомление о необходимости ТО"""
        if users is None:
            users = User.query.filter(
                User.is_active == True,
                User.role.in_([UserRole.ADMIN, UserRole.MANAGER])
            ).all()
        
        for user in users:
            # Проверяем, нет ли уже такого уведомления за последний час
            existing = Notification.query.filter(
                Notification.user_id == user.id,
                Notification.vehicle_id == vehicle.id,
                Notification.notification_type == NotificationType.MAINTENANCE_DUE,
                Notification.created_at > datetime.utcnow() - timedelta(hours=1)
            ).first()
            
            if not existing:
                NotificationService.create_notification(
                    user_id=user.id,
                    notification_type=NotificationType.MAINTENANCE_DUE,
                    title=f'Требуется ТО: {vehicle.registration_number}',
                    message=f'Транспортное средство {vehicle.display_name} требует технического обслуживания. '
                            f'Пробег с последнего ТО: {vehicle.km_since_last_maintenance:,} км.',
                    vehicle_id=vehicle.id,
                    link=f'/vehicles/{vehicle.id}',
                    priority=NotificationPriority.HIGH
                )
    
    @staticmethod
    def notify_maintenance_soon(vehicle, km_left=None, days_left=None, users=None):
        """Уведомление о скором ТО"""
        if users is None:
            users = User.query.filter(
                User.is_active == True,
                User.role.in_([UserRole.ADMIN, UserRole.MANAGER])
            ).all()
        
        message_parts = [f'Транспортное средство {vehicle.display_name} скоро потребует ТО.']
        if km_left is not None:
            message_parts.append(f'Осталось: {km_left:,} км.')
        if days_left is not None:
            message_parts.append(f'Осталось дней: {days_left}.')
        
        for user in users:
            existing = Notification.query.filter(
                Notification.user_id == user.id,
                Notification.vehicle_id == vehicle.id,
                Notification.notification_type == NotificationType.MAINTENANCE_SOON,
                Notification.created_at > datetime.utcnow() - timedelta(hours=24)
            ).first()
            
            if not existing:
                NotificationService.create_notification(
                    user_id=user.id,
                    notification_type=NotificationType.MAINTENANCE_SOON,
                    title=f'Скоро ТО: {vehicle.registration_number}',
                    message=' '.join(message_parts),
                    vehicle_id=vehicle.id,
                    link=f'/vehicles/{vehicle.id}',
                    priority=NotificationPriority.NORMAL
                )
    
    @staticmethod
    def notify_insurance_expiring(vehicle, days_left, users=None):
        """Уведомление об истекающей страховке"""
        if users is None:
            users = User.query.filter(
                User.is_active == True,
                User.role.in_([UserRole.ADMIN, UserRole.MANAGER])
            ).all()
        
        for user in users:
            existing = Notification.query.filter(
                Notification.user_id == user.id,
                Notification.vehicle_id == vehicle.id,
                Notification.notification_type == NotificationType.INSURANCE_EXPIRING,
                Notification.created_at > datetime.utcnow() - timedelta(hours=24)
            ).first()
            
            if not existing:
                NotificationService.create_notification(
                    user_id=user.id,
                    notification_type=NotificationType.INSURANCE_EXPIRING,
                    title=f'Истекает страховка: {vehicle.registration_number}',
                    message=f'Страховка для {vehicle.display_name} истекает через {days_left} дн. '
                            f'({vehicle.insurance_expires.strftime("%d.%m.%Y")})',
                    vehicle_id=vehicle.id,
                    link=f'/vehicles/{vehicle.id}/edit',
                    priority=NotificationPriority.HIGH if days_left <= 7 else NotificationPriority.NORMAL
                )
    
    @staticmethod
    def notify_inspection_expiring(vehicle, days_left, users=None):
        """Уведомление об истекающем техосмотре"""
        if users is None:
            users = User.query.filter(
                User.is_active == True,
                User.role.in_([UserRole.ADMIN, UserRole.MANAGER])
            ).all()
        
        for user in users:
            existing = Notification.query.filter(
                Notification.user_id == user.id,
                Notification.vehicle_id == vehicle.id,
                Notification.notification_type == NotificationType.INSPECTION_EXPIRING,
                Notification.created_at > datetime.utcnow() - timedelta(hours=24)
            ).first()
            
            if not existing:
                NotificationService.create_notification(
                    user_id=user.id,
                    notification_type=NotificationType.INSPECTION_EXPIRING,
                    title=f'Истекает техосмотр: {vehicle.registration_number}',
                    message=f'Техосмотр для {vehicle.display_name} истекает через {days_left} дн. '
                            f'({vehicle.tech_inspection_expires.strftime("%d.%m.%Y")})',
                    vehicle_id=vehicle.id,
                    link=f'/vehicles/{vehicle.id}/edit',
                    priority=NotificationPriority.HIGH if days_left <= 7 else NotificationPriority.NORMAL
                )
    
    @staticmethod
    def notify_maintenance_completed(maintenance, users=None):
        """Уведомление о завершении ТО"""
        if users is None:
            users = User.query.filter(
                User.is_active == True,
                User.role.in_([UserRole.ADMIN, UserRole.MANAGER])
            ).all()
        
        vehicle = maintenance.vehicle
        
        for user in users:
            NotificationService.create_notification(
                user_id=user.id,
                notification_type=NotificationType.MAINTENANCE_COMPLETED,
                title=f'ТО завершено: {vehicle.registration_number}',
                message=f'Техническое обслуживание {maintenance.maintenance_type.get_display_name()} '
                        f'для {vehicle.display_name} успешно завершено.',
                vehicle_id=vehicle.id,
                maintenance_id=maintenance.id,
                link=f'/maintenance/{maintenance.id}',
                priority=NotificationPriority.NORMAL
            )
