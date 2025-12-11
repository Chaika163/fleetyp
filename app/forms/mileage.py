"""
Формы для записей пробега
"""
from datetime import date
from flask_wtf import FlaskForm
from wtforms import (StringField, IntegerField, FloatField, SelectField, 
                     TextAreaField, DateField, DecimalField, SubmitField)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError

from app.models.vehicle import Vehicle, VehicleStatus
from app.models.mileage import MileageRecord


class MileageForm(FlaskForm):
    """Форма записи пробега"""
    
    vehicle_id = SelectField('Транспортное средство', coerce=int, validators=[
        DataRequired(message='Выберите транспортное средство')
    ])
    
    record_date = DateField('Дата', validators=[
        DataRequired(message='Укажите дату')
    ])
    
    mileage = IntegerField('Показание одометра (км)', validators=[
        DataRequired(message='Введите показание одометра'),
        NumberRange(min=0, max=10000000, message='Некорректное значение пробега')
    ])
    
    fuel_consumed = FloatField('Заправлено топлива (л)', validators=[
        Optional(),
        NumberRange(min=0, max=1000, message='Некорректное количество топлива')
    ])
    
    fuel_cost = DecimalField('Стоимость топлива (₽)', validators=[
        Optional(),
        NumberRange(min=0, message='Стоимость не может быть отрицательной')
    ])
    
    route_description = StringField('Маршрут', validators=[
        Optional(),
        Length(max=256)
    ])
    
    driver_name = StringField('Водитель', validators=[
        Optional(),
        Length(max=128)
    ])
    
    notes = TextAreaField('Примечания', validators=[
        Optional(),
        Length(max=1000)
    ])
    
    submit = SubmitField('Сохранить')
    
    def __init__(self, *args, **kwargs):
        self.original_record = kwargs.pop('original_record', None)
        super(MileageForm, self).__init__(*args, **kwargs)
        
        vehicles = Vehicle.query.filter(
            Vehicle.status != VehicleStatus.DECOMMISSIONED
        ).order_by(Vehicle.registration_number).all()
        self.vehicle_id.choices = [(0, '-- Выберите ТС --')] + [
            (v.id, f'{v.display_name} (текущий: {v.current_mileage:,} км)') for v in vehicles
        ]
    
    def validate_vehicle_id(self, field):
        """Проверка выбора ТС"""
        if field.data == 0:
            raise ValidationError('Выберите транспортное средство')
        vehicle = Vehicle.query.get(field.data)
        if not vehicle:
            raise ValidationError('Транспортное средство не найдено')
    
    def validate_record_date(self, field):
        """Проверка даты"""
        if field.data > date.today():
            raise ValidationError('Дата не может быть в будущем')
        
        # Проверка на дублирование
        if self.vehicle_id.data:
            existing = MileageRecord.query.filter_by(
                vehicle_id=self.vehicle_id.data,
                record_date=field.data
            ).first()
            
            if existing:
                if not self.original_record or existing.id != self.original_record.id:
                    raise ValidationError('Запись за эту дату уже существует')
    
    def validate_mileage(self, field):
        """Проверка пробега"""
        if not self.vehicle_id.data:
            return
        
        vehicle = Vehicle.query.get(self.vehicle_id.data)
        if not vehicle:
            return
        
        # Проверяем, что пробег не меньше предыдущего
        if self.record_date.data:
            previous = MileageRecord.query.filter(
                MileageRecord.vehicle_id == self.vehicle_id.data,
                MileageRecord.record_date < self.record_date.data
            ).order_by(MileageRecord.record_date.desc()).first()
            
            if previous and field.data < previous.mileage:
                raise ValidationError(f'Пробег не может быть меньше предыдущего ({previous.mileage:,} км от {previous.record_date.strftime("%d.%m.%Y")})')


class MileageFilterForm(FlaskForm):
    """Форма фильтрации записей пробега"""
    
    vehicle_id = SelectField('Транспортное средство', coerce=int, validators=[Optional()])
    date_from = DateField('С', validators=[Optional()])
    date_to = DateField('По', validators=[Optional()])
    driver_name = StringField('Водитель', validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        super(MileageFilterForm, self).__init__(*args, **kwargs)
        
        vehicles = Vehicle.query.order_by(Vehicle.registration_number).all()
        self.vehicle_id.choices = [(0, 'Все ТС')] + [
            (v.id, v.display_name) for v in vehicles
        ]
