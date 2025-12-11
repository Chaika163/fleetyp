"""
Модель подразделения
"""
from datetime import datetime
from app import db


class Department(db.Model):
    """Подразделение предприятия"""
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), unique=True, nullable=False)
    code = db.Column(db.String(16), unique=True)
    description = db.Column(db.Text)
    head_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Связи
    head = db.relationship('User', foreign_keys=[head_id], backref='managed_departments')
    vehicles = db.relationship('Vehicle', backref='department_rel', lazy='dynamic')
    
    def __repr__(self):
        return f'<Department {self.name}>'
    
    @staticmethod
    def get_choices():
        """Список для выбора в форме"""
        departments = Department.query.filter_by(is_active=True).order_by(Department.name).all()
        return [(d.id, d.name) for d in departments]
