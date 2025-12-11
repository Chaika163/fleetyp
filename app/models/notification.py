"""
Модель уведомления
"""
from datetime import datetime
from enum import Enum

from app import db


class NotificationType(Enum):
    """Типы уведомлений"""
    MAINTENANCE_DUE = 'maintenance_due'  # ТО требуется
    MAINTENANCE_SOON = 'maintenance_soon'  # ТО скоро
    INSURANCE_EXPIRING = 'insurance_expiring'  # Страховка истекает
    INSPECTION_EXPIRING = 'inspection_expiring'  # Техосмотр истекает
    MAINTENANCE_COMPLETED = 'maintenance_completed'  # ТО завершено
    SYSTEM = 'system'  # Системное
    
    @classmethod
    def choices(cls):
        return [(t.value, t.name) for t in cls]
    
    def get_display_name(self):
        names = {
            'maintenance_due': 'Требуется ТО',
            'maintenance_soon': 'Скоро ТО',
            'insurance_expiring': 'Истекает страховка',
            'inspection_expiring': 'Истекает техосмотр',
            'maintenance_completed': 'ТО завершено',
            'system': 'Системное'
        }
        return names.get(self.value, self.value)
    
    def get_icon(self):
        icons = {
            'maintenance_due': 'bi-exclamation-triangle-fill',
            'maintenance_soon': 'bi-clock-fill',
            'insurance_expiring': 'bi-shield-exclamation',
            'inspection_expiring': 'bi-file-earmark-x',
            'maintenance_completed': 'bi-check-circle-fill',
            'system': 'bi-info-circle-fill'
        }
        return icons.get(self.value, 'bi-bell-fill')
    
    def get_color(self):
        colors = {
            'maintenance_due': 'danger',
            'maintenance_soon': 'warning',
            'insurance_expiring': 'warning',
            'inspection_expiring': 'warning',
            'maintenance_completed': 'success',
            'system': 'info'
        }
        return colors.get(self.value, 'secondary')


class NotificationPriority(Enum):
    """Приоритет уведомления"""
    LOW = 'low'
    NORMAL = 'normal'
    HIGH = 'high'
    URGENT = 'urgent'
    
    def get_display_name(self):
        names = {
            'low': 'Низкий',
            'normal': 'Обычный',
            'high': 'Высокий',
            'urgent': 'Срочный'
        }
        return names.get(self.value, self.value)


class Notification(db.Model):
    """Модель уведомления"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Тип и приоритет
    notification_type = db.Column(db.Enum(NotificationType), nullable=False)
    priority = db.Column(db.Enum(NotificationPriority), default=NotificationPriority.NORMAL)
    
    # Содержимое
    title = db.Column(db.String(128), nullable=False)
    message = db.Column(db.Text, nullable=False)
    
    # Связь с объектами
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'))
    maintenance_id = db.Column(db.Integer, db.ForeignKey('maintenance.id'))
    
    # Ссылка для перехода
    link = db.Column(db.String(256))
    
    # Статус
    is_read = db.Column(db.Boolean, default=False)
    read_at = db.Column(db.DateTime)
    
    # Email
    email_sent = db.Column(db.Boolean, default=False)
    email_sent_at = db.Column(db.DateTime)
    
    # Метаданные
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Связи
    user = db.relationship('User', back_populates='notifications')
    vehicle = db.relationship('Vehicle')
    maintenance = db.relationship('Maintenance')
    
    def __repr__(self):
        return f'<Notification {self.id} - {self.notification_type.value}>'
    
    def mark_as_read(self):
        """Отметить как прочитанное"""
        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.utcnow()
            db.session.commit()
    
    def to_dict(self):
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'type': self.notification_type.value,
            'type_display': self.notification_type.get_display_name(),
            'icon': self.notification_type.get_icon(),
            'color': self.notification_type.get_color(),
            'priority': self.priority.value,
            'title': self.title,
            'message': self.message,
            'link': self.link,
            'is_read': self.is_read,
            'vehicle_name': self.vehicle.display_name if self.vehicle else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'time_ago': self._time_ago()
        }
    
    def _time_ago(self):
        """Время с момента создания"""
        if not self.created_at:
            return ''
        
        delta = datetime.utcnow() - self.created_at
        seconds = delta.total_seconds()
        
        if seconds < 60:
            return 'только что'
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f'{minutes} мин. назад'
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f'{hours} ч. назад'
        elif seconds < 604800:
            days = int(seconds / 86400)
            return f'{days} дн. назад'
        else:
            return self.created_at.strftime('%d.%m.%Y')
