"""
Модель технического обслуживания
"""
from datetime import datetime, date
from enum import Enum
from decimal import Decimal

from app import db


class MaintenanceType(Enum):
    """Типы технического обслуживания"""
    SCHEDULED = 'scheduled'  # Плановое ТО
    REPAIR = 'repair'  # Ремонт
    INSPECTION = 'inspection'  # Диагностика
    TIRE_CHANGE = 'tire_change'  # Замена шин
    OIL_CHANGE = 'oil_change'  # Замена масла
    BRAKE_SERVICE = 'brake_service'  # Тормозная система
    ENGINE_REPAIR = 'engine_repair'  # Ремонт двигателя
    BODY_REPAIR = 'body_repair'  # Кузовной ремонт
    ELECTRICAL = 'electrical'  # Электрика
    OTHER = 'other'  # Прочее
    
    @classmethod
    def choices(cls):
        return [(t.value, t.name) for t in cls]
    
    def get_display_name(self):
        names = {
            'scheduled': 'Плановое ТО',
            'repair': 'Ремонт',
            'inspection': 'Диагностика',
            'tire_change': 'Замена шин',
            'oil_change': 'Замена масла',
            'brake_service': 'Тормозная система',
            'engine_repair': 'Ремонт двигателя',
            'body_repair': 'Кузовной ремонт',
            'electrical': 'Электрика',
            'other': 'Прочее'
        }
        return names.get(self.value, self.value)
    
    def get_icon(self):
        icons = {
            'scheduled': 'bi-calendar-check',
            'repair': 'bi-tools',
            'inspection': 'bi-search',
            'tire_change': 'bi-circle',
            'oil_change': 'bi-droplet',
            'brake_service': 'bi-stop-circle',
            'engine_repair': 'bi-gear',
            'body_repair': 'bi-car-front',
            'electrical': 'bi-lightning',
            'other': 'bi-three-dots'
        }
        return icons.get(self.value, 'bi-wrench')


class MaintenanceStatus(Enum):
    """Статусы обслуживания"""
    PLANNED = 'planned'  # Запланировано
    IN_PROGRESS = 'in_progress'  # В процессе
    COMPLETED = 'completed'  # Завершено
    CANCELLED = 'cancelled'  # Отменено
    
    @classmethod
    def choices(cls):
        return [(s.value, s.name) for s in cls]
    
    def get_display_name(self):
        names = {
            'planned': 'Запланировано',
            'in_progress': 'В процессе',
            'completed': 'Завершено',
            'cancelled': 'Отменено'
        }
        return names.get(self.value, self.value)
    
    def get_badge_class(self):
        classes = {
            'planned': 'bg-info',
            'in_progress': 'bg-warning',
            'completed': 'bg-success',
            'cancelled': 'bg-secondary'
        }
        return classes.get(self.value, 'bg-secondary')


class Maintenance(db.Model):
    """Модель записи о техническом обслуживании"""
    __tablename__ = 'maintenance'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False, index=True)
    
    # Тип и статус
    maintenance_type = db.Column(db.Enum(MaintenanceType), default=MaintenanceType.SCHEDULED, nullable=False)
    status = db.Column(db.Enum(MaintenanceStatus), default=MaintenanceStatus.PLANNED, nullable=False)
    
    # Даты
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    start_date = db.Column(db.Date)
    completion_date = db.Column(db.Date)
    
    # Пробег
    mileage_at_service = db.Column(db.Integer)
    
    # Описание работ
    description = db.Column(db.Text, nullable=False)
    work_performed = db.Column(db.Text)
    
    # Запчасти и материалы
    parts_used = db.Column(db.Text)
    
    # Финансы
    parts_cost = db.Column(db.Numeric(12, 2), default=0)
    labor_cost = db.Column(db.Numeric(12, 2), default=0)
    total_cost = db.Column(db.Numeric(12, 2), default=0)
    
    # Сервис
    service_center = db.Column(db.String(128))
    mechanic_name = db.Column(db.String(128))
    
    # Гарантия на работы
    warranty_months = db.Column(db.Integer, default=0)
    warranty_km = db.Column(db.Integer, default=0)
    
    # Следующее ТО
    next_service_km = db.Column(db.Integer)
    next_service_date = db.Column(db.Date)
    
    # Приоритет
    is_urgent = db.Column(db.Boolean, default=False)
    
    # Примечания
    notes = db.Column(db.Text)
    
    # Метаданные
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Связи
    vehicle = db.relationship('Vehicle', back_populates='maintenance_records')
    created_by = db.relationship('User', foreign_keys=[created_by_id])
    
    def __repr__(self):
        return f'<Maintenance {self.id} - {self.vehicle.registration_number if self.vehicle else "N/A"}>'
    
    @property
    def is_overdue(self):
        """Просрочено ли обслуживание"""
        if self.status in [MaintenanceStatus.COMPLETED, MaintenanceStatus.CANCELLED]:
            return False
        return self.scheduled_date < date.today()
    
    @property
    def days_until_scheduled(self):
        """Дней до запланированной даты"""
        if self.scheduled_date:
            return (self.scheduled_date - date.today()).days
        return None
    
    @property
    def duration_days(self):
        """Длительность обслуживания в днях"""
        if self.start_date and self.completion_date:
            return (self.completion_date - self.start_date).days + 1
        return None
    
    def calculate_total_cost(self):
        """Расчёт общей стоимости"""
        parts = self.parts_cost or Decimal('0')
        labor = self.labor_cost or Decimal('0')
        self.total_cost = parts + labor
        return self.total_cost
    
    def complete(self, mileage, work_performed=None, completion_date=None):
        """Завершение обслуживания"""
        self.status = MaintenanceStatus.COMPLETED
        self.completion_date = completion_date or date.today()
        self.mileage_at_service = mileage
        if work_performed:
            self.work_performed = work_performed
        
        # Обновляем информацию о ТО в транспортном средстве
        if self.vehicle and self.maintenance_type == MaintenanceType.SCHEDULED:
            self.vehicle.last_maintenance_date = self.completion_date
            self.vehicle.last_maintenance_mileage = mileage
            self.vehicle.status = VehicleStatus.ACTIVE
        
        db.session.commit()
    
    def cancel(self, reason=None):
        """Отмена обслуживания"""
        self.status = MaintenanceStatus.CANCELLED
        if reason:
            self.notes = f'{self.notes}\n\nПричина отмены: {reason}' if self.notes else f'Причина отмены: {reason}'
        
        if self.vehicle:
            self.vehicle.status = VehicleStatus.ACTIVE
        
        db.session.commit()
    
    def start(self):
        """Начало обслуживания"""
        self.status = MaintenanceStatus.IN_PROGRESS
        self.start_date = date.today()
        
        if self.vehicle:
            self.vehicle.status = VehicleStatus.IN_MAINTENANCE
        
        db.session.commit()
    
    def to_dict(self):
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_name': self.vehicle.display_name if self.vehicle else None,
            'maintenance_type': self.maintenance_type.value,
            'maintenance_type_display': self.maintenance_type.get_display_name(),
            'status': self.status.value,
            'status_display': self.status.get_display_name(),
            'scheduled_date': self.scheduled_date.isoformat() if self.scheduled_date else None,
            'completion_date': self.completion_date.isoformat() if self.completion_date else None,
            'description': self.description,
            'total_cost': float(self.total_cost) if self.total_cost else 0,
            'is_overdue': self.is_overdue,
            'is_urgent': self.is_urgent,
            'service_center': self.service_center
        }


# Импорт для типизации
from app.models.vehicle import VehicleStatus
