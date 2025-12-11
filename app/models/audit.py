"""
Модель аудита действий
"""
from datetime import datetime
from enum import Enum

from app import db


class AuditAction(Enum):
    """Типы действий для аудита"""
    CREATE = 'create'
    UPDATE = 'update'
    DELETE = 'delete'
    LOGIN = 'login'
    LOGOUT = 'logout'
    EXPORT = 'export'
    IMPORT = 'import'
    
    def get_display_name(self):
        names = {
            'create': 'Создание',
            'update': 'Изменение',
            'delete': 'Удаление',
            'login': 'Вход',
            'logout': 'Выход',
            'export': 'Экспорт',
            'import': 'Импорт'
        }
        return names.get(self.value, self.value)
    
    def get_icon(self):
        icons = {
            'create': 'bi-plus-circle',
            'update': 'bi-pencil',
            'delete': 'bi-trash',
            'login': 'bi-box-arrow-in-right',
            'logout': 'bi-box-arrow-right',
            'export': 'bi-download',
            'import': 'bi-upload'
        }
        return icons.get(self.value, 'bi-activity')
    
    def get_color(self):
        colors = {
            'create': 'success',
            'update': 'warning',
            'delete': 'danger',
            'login': 'info',
            'logout': 'secondary',
            'export': 'primary',
            'import': 'primary'
        }
        return colors.get(self.value, 'secondary')


class AuditLog(db.Model):
    """Модель записи аудита"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    
    # Действие
    action = db.Column(db.Enum(AuditAction), nullable=False)
    
    # Объект действия
    entity_type = db.Column(db.String(64), nullable=False)  # vehicle, maintenance, user, etc.
    entity_id = db.Column(db.Integer)
    entity_name = db.Column(db.String(128))
    
    # Детали
    description = db.Column(db.Text)
    old_values = db.Column(db.JSON)  # Предыдущие значения (для update)
    new_values = db.Column(db.JSON)  # Новые значения
    
    # Метаданные запроса
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(256))
    
    # Время
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Связи
    user = db.relationship('User', back_populates='audit_logs')
    
    def __repr__(self):
        return f'<AuditLog {self.id} - {self.action.value} {self.entity_type}>'
    
    @classmethod
    def log(cls, user, action, entity_type, entity_id=None, entity_name=None,
            description=None, old_values=None, new_values=None, request=None):
        """Создание записи аудита"""
        log_entry = cls(
            user_id=user.id if user else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            description=description,
            old_values=old_values,
            new_values=new_values
        )
        
        if request:
            log_entry.ip_address = request.remote_addr
            log_entry.user_agent = request.user_agent.string[:256] if request.user_agent.string else None
        
        db.session.add(log_entry)
        db.session.commit()
        
        return log_entry
    
    def to_dict(self):
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.user.short_name if self.user else 'Система',
            'action': self.action.value,
            'action_display': self.action.get_display_name(),
            'action_icon': self.action.get_icon(),
            'action_color': self.action.get_color(),
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'entity_name': self.entity_name,
            'description': self.description,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'created_at_formatted': self.created_at.strftime('%d.%m.%Y %H:%M') if self.created_at else None
        }
