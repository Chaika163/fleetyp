"""
Модель записи пробега
"""
from datetime import datetime, date

from app import db


class MileageRecord(db.Model):
    """Модель записи о пробеге"""
    __tablename__ = 'mileage_records'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False, index=True)
    
    # Дата и пробег
    record_date = db.Column(db.Date, nullable=False, index=True)
    mileage = db.Column(db.Integer, nullable=False)
    
    # Дополнительная информация
    fuel_consumed = db.Column(db.Float)  # Литры
    fuel_cost = db.Column(db.Numeric(10, 2))  # Рубли
    route_description = db.Column(db.String(256))
    
    # Водитель
    driver_name = db.Column(db.String(128))
    
    # Примечания
    notes = db.Column(db.Text)
    
    # Метаданные
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Связи
    vehicle = db.relationship('Vehicle', back_populates='mileage_records')
    created_by = db.relationship('User', foreign_keys=[created_by_id])
    
    # Уникальный индекс: одна запись на ТС в день
    __table_args__ = (
        db.UniqueConstraint('vehicle_id', 'record_date', name='uix_vehicle_date'),
    )
    
    def __repr__(self):
        return f'<MileageRecord {self.vehicle_id} - {self.record_date}: {self.mileage} km>'
    
    @property
    def daily_mileage(self):
        """Дневной пробег (разница с предыдущей записью)"""
        previous = MileageRecord.query.filter(
            MileageRecord.vehicle_id == self.vehicle_id,
            MileageRecord.record_date < self.record_date
        ).order_by(MileageRecord.record_date.desc()).first()
        
        if previous:
            return self.mileage - previous.mileage
        return 0
    
    @property
    def fuel_efficiency(self):
        """Расход топлива л/100км"""
        if self.fuel_consumed and self.daily_mileage and self.daily_mileage > 0:
            return (self.fuel_consumed / self.daily_mileage) * 100
        return None
    
    def to_dict(self):
        """Преобразование в словарь"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_name': self.vehicle.display_name if self.vehicle else None,
            'record_date': self.record_date.isoformat() if self.record_date else None,
            'mileage': self.mileage,
            'daily_mileage': self.daily_mileage,
            'fuel_consumed': self.fuel_consumed,
            'fuel_cost': float(self.fuel_cost) if self.fuel_cost else None,
            'fuel_efficiency': self.fuel_efficiency,
            'driver_name': self.driver_name,
            'route_description': self.route_description
        }
