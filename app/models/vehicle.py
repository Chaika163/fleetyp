"""
Модель транспортного средства
"""
from datetime import datetime, date
from enum import Enum

from app import db


class VehicleType(Enum):
    """Типы транспортных средств"""
    CAR = 'car'
    TRUCK = 'truck'
    BUS = 'bus'
    MINIBUS = 'minibus'
    SPECIAL = 'special'
    MOTORCYCLE = 'motorcycle'
    
    @classmethod
    def choices(cls):
        return [(t.value, t.name) for t in cls]
    
    def get_display_name(self):
        names = {
            'car': 'Легковой автомобиль',
            'truck': 'Грузовик',
            'bus': 'Автобус',
            'minibus': 'Микроавтобус',
            'special': 'Спецтехника',
            'motorcycle': 'Мотоцикл'
        }
        return names.get(self.value, self.value)


class FuelType(Enum):
    """Типы топлива"""
    PETROL_92 = 'petrol_92'
    PETROL_95 = 'petrol_95'
    PETROL_98 = 'petrol_98'
    DIESEL = 'diesel'
    GAS = 'gas'
    ELECTRIC = 'electric'
    HYBRID = 'hybrid'
    
    @classmethod
    def choices(cls):
        return [(f.value, f.name) for f in cls]
    
    def get_display_name(self):
        names = {
            'petrol_92': 'АИ-92',
            'petrol_95': 'АИ-95',
            'petrol_98': 'АИ-98',
            'diesel': 'Дизель',
            'gas': 'Газ',
            'electric': 'Электро',
            'hybrid': 'Гибрид'
        }
        return names.get(self.value, self.value)


class VehicleStatus(Enum):
    """Статусы транспортного средства"""
    ACTIVE = 'active'
    IN_MAINTENANCE = 'in_maintenance'
    RESERVED = 'reserved'
    DECOMMISSIONED = 'decommissioned'
    
    def get_display_name(self):
        names = {
            'active': 'Активен',
            'in_maintenance': 'На ТО',
            'reserved': 'Зарезервирован',
            'decommissioned': 'Списан'
        }
        return names.get(self.value, self.value)
    
    def get_badge_class(self):
        classes = {
            'active': 'bg-success',
            'in_maintenance': 'bg-warning',
            'reserved': 'bg-info',
            'decommissioned': 'bg-secondary'
        }
        return classes.get(self.value, 'bg-secondary')


class Vehicle(db.Model):
    """Модель транспортного средства"""
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Основная информация
    registration_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    vin = db.Column(db.String(17), unique=True, nullable=False)
    brand = db.Column(db.String(64), nullable=False)
    model = db.Column(db.String(64), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    color = db.Column(db.String(32))
    
    # Классификация
    vehicle_type = db.Column(db.Enum(VehicleType), default=VehicleType.CAR, nullable=False)
    fuel_type = db.Column(db.Enum(FuelType), default=FuelType.PETROL_95, nullable=False)
    status = db.Column(db.Enum(VehicleStatus), default=VehicleStatus.ACTIVE, nullable=False)
    
    # Технические характеристики
    engine_volume = db.Column(db.Float)  # Объем двигателя в литрах
    engine_power = db.Column(db.Integer)  # Мощность в л.с.
    fuel_consumption = db.Column(db.Float)  # Расход топлива л/100км
    
    # Пробег
    current_mileage = db.Column(db.Integer, default=0, nullable=False)
    initial_mileage = db.Column(db.Integer, default=0)
    
    # Страховка и документы
    insurance_number = db.Column(db.String(64))
    insurance_expires = db.Column(db.Date)
    tech_inspection_expires = db.Column(db.Date)
    
    # ТО
    last_maintenance_date = db.Column(db.Date)
    last_maintenance_mileage = db.Column(db.Integer, default=0)
    maintenance_interval_km = db.Column(db.Integer, default=10000)  # Интервал ТО в км
    maintenance_interval_months = db.Column(db.Integer, default=6)  # Интервал ТО в месяцах
    
    # Приобретение
    purchase_date = db.Column(db.Date)
    purchase_price = db.Column(db.Numeric(12, 2))
    
    # Ответственный и подразделение
    responsible_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'))
    
    # Примечания
    notes = db.Column(db.Text)
    
    # Метаданные
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Связи
    responsible_user = db.relationship('User', foreign_keys=[responsible_user_id], backref='responsible_vehicles')
    maintenance_records = db.relationship('Maintenance', back_populates='vehicle', 
                                          lazy='dynamic', cascade='all, delete-orphan')
    mileage_records = db.relationship('MileageRecord', back_populates='vehicle', 
                                      lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Vehicle {self.registration_number}>'
    
    @property
    def display_name(self):
        """Отображаемое название ТС"""
        return f'{self.brand} {self.model} ({self.registration_number})'
    
    @property
    def short_name(self):
        """Краткое название"""
        return f'{self.brand} {self.model}'
    
    @property
    def age(self):
        """Возраст ТС в годах"""
        return date.today().year - self.year
    
    @property
    def km_since_last_maintenance(self):
        """Пробег с последнего ТО"""
        return self.current_mileage - (self.last_maintenance_mileage or 0)
    
    @property
    def km_until_next_maintenance(self):
        """Пробег до следующего ТО"""
        return self.maintenance_interval_km - self.km_since_last_maintenance
    
    @property
    def days_until_next_maintenance(self):
        """Дней до следующего планового ТО по времени"""
        if not self.last_maintenance_date:
            return None
        from dateutil.relativedelta import relativedelta
        next_date = self.last_maintenance_date + relativedelta(months=self.maintenance_interval_months)
        return (next_date - date.today()).days
    
    @property
    def needs_maintenance(self):
        """Требуется ли ТО"""
        # По пробегу
        if self.km_until_next_maintenance <= 0:
            return True
        # По времени
        days = self.days_until_next_maintenance
        if days is not None and days <= 0:
            return True
        return False
    
    @property
    def maintenance_warning(self):
        """Предупреждение о скором ТО"""
        from flask import current_app
        warning_km = current_app.config.get('MAINTENANCE_WARNING_KM', 500)
        warning_days = current_app.config.get('MAINTENANCE_WARNING_DAYS', 7)
        
        # Предупреждение по пробегу
        if 0 < self.km_until_next_maintenance <= warning_km:
            return True
        # Предупреждение по времени
        days = self.days_until_next_maintenance
        if days is not None and 0 < days <= warning_days:
            return True
        return False
    
    @property
    def insurance_expired(self):
        """Истекла ли страховка"""
        if not self.insurance_expires:
            return None
        return self.insurance_expires < date.today()
    
    @property
    def tech_inspection_expired(self):
        """Истёк ли техосмотр"""
        if not self.tech_inspection_expires:
            return None
        return self.tech_inspection_expires < date.today()
    
    def update_mileage(self, new_mileage):
        """Обновление пробега"""
        if new_mileage > self.current_mileage:
            self.current_mileage = new_mileage
            db.session.commit()
            return True
        return False
    
    def calculate_average_daily_mileage(self, days=30):
        from datetime import timedelta
        start_date = date.today() - timedelta(days=days)
        
        records = self.mileage_records.filter(
            MileageRecord.record_date >= start_date
        ).order_by(MileageRecord.record_date.asc()).all()
        
        if len(records) < 2:
            from flask import current_app
            return current_app.config.get('DEFAULT_DAILY_MILEAGE', 100)
        
        total_km = records[-1].mileage - records[0].mileage
        days_diff = (records[-1].record_date - records[0].record_date).days
        
        if days_diff > 0:
            return total_km / days_diff
        return current_app.config.get('DEFAULT_DAILY_MILEAGE', 100)
    
    def predict_next_maintenance_date(self):
        avg_daily = self.calculate_average_daily_mileage()
        if avg_daily <= 0:
            return None
        
        km_left = self.km_until_next_maintenance
        if km_left <= 0:
            return date.today()
        
        from datetime import timedelta
        days_until = int(km_left / avg_daily)
        return date.today() + timedelta(days=days_until)
    
    def to_dict(self):
        return {
            'id': self.id,
            'registration_number': self.registration_number,
            'vin': self.vin,
            'brand': self.brand,
            'model': self.model,
            'display_name': self.display_name,
            'year': self.year,
            'color': self.color,
            'vehicle_type': self.vehicle_type.value,
            'vehicle_type_display': self.vehicle_type.get_display_name(),
            'fuel_type': self.fuel_type.value,
            'fuel_type_display': self.fuel_type.get_display_name(),
            'status': self.status.value,
            'status_display': self.status.get_display_name(),
            'current_mileage': self.current_mileage,
            'km_until_next_maintenance': self.km_until_next_maintenance,
            'needs_maintenance': self.needs_maintenance,
            'maintenance_warning': self.maintenance_warning,
            'responsible_person': self.responsible_user.full_name if self.responsible_user else None,
            'department': self.department_rel.name if self.department_rel else None
        }


# Импорт для типизации
from app.models.mileage import MileageRecord
