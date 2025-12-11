"""
Модель пользователя
"""
from datetime import datetime
from enum import Enum
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from app import db, login_manager


class UserRole(Enum):
    """Роли пользователей"""
    ADMIN = 'admin'
    MANAGER = 'manager'
    OPERATOR = 'operator'
    
    @classmethod
    def choices(cls):
        return [(role.value, role.name) for role in cls]
    
    def get_display_name(self):
        names = {
            'admin': 'Администратор',
            'manager': 'Менеджер',
            'operator': 'Оператор'
        }
        return names.get(self.value, self.value)


class User(UserMixin, db.Model):
    """Модель пользователя системы"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    patronymic = db.Column(db.String(64))
    phone = db.Column(db.String(20))
    role = db.Column(db.Enum(UserRole), default=UserRole.OPERATOR, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    email_notifications = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Связи
    notifications = db.relationship('Notification', back_populates='user', lazy='dynamic',
                                    cascade='all, delete-orphan')
    audit_logs = db.relationship('AuditLog', back_populates='user', lazy='dynamic')
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    @property
    def full_name(self):
        """Полное имя пользователя"""
        parts = [self.last_name, self.first_name]
        if self.patronymic:
            parts.append(self.patronymic)
        return ' '.join(parts)
    
    @property
    def short_name(self):
        """Краткое имя (Фамилия И.О.)"""
        result = self.last_name
        if self.first_name:
            result += f' {self.first_name[0]}.'
        if self.patronymic:
            result += f'{self.patronymic[0]}.'
        return result
    
    def set_password(self, password):
        """Установка пароля"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Проверка пароля"""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """Проверка роли администратора"""
        return self.role == UserRole.ADMIN
    
    def is_manager(self):
        """Проверка роли менеджера"""
        return self.role == UserRole.MANAGER
    
    def is_operator(self):
        """Проверка роли оператора"""
        return self.role == UserRole.OPERATOR
    
    def can_edit(self):
        """Может ли редактировать данные"""
        return self.role in [UserRole.ADMIN, UserRole.MANAGER]
    
    def can_delete(self):
        """Может ли удалять данные"""
        return self.role == UserRole.ADMIN
    
    def can_manage_users(self):
        """Может ли управлять пользователями"""
        return self.role == UserRole.ADMIN
    
    def update_last_login(self):
        """Обновление времени последнего входа"""
        self.last_login = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'patronymic': self.patronymic,
            'full_name': self.full_name,
            'phone': self.phone,
            'role': self.role.value,
            'role_display': self.role.get_display_name(),
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }


@login_manager.user_loader
def load_user(id):
    """Загрузка пользователя для Flask-Login"""
    return User.query.get(int(id))
