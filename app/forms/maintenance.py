"""
Формы для технического обслуживания
"""
from datetime import date
from flask_wtf import FlaskForm
from wtforms import (StringField, IntegerField, SelectField, TextAreaField, 
                     DateField, DecimalField, BooleanField, SubmitField)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError

from app.models.vehicle import Vehicle, VehicleStatus
from app.models.maintenance import MaintenanceType, MaintenanceStatus


class MaintenanceForm(FlaskForm):
    """Форма создания/редактирования записи ТО"""
    
    vehicle_id = SelectField('Транспортное средство', coerce=int, validators=[
        DataRequired(message='Выберите транспортное средство')
    ])
    
    maintenance_type = SelectField('Тип обслуживания', validators=[
        DataRequired(message='Выберите тип обслуживания')
    ])
    
    scheduled_date = DateField('Запланированная дата', validators=[
        DataRequired(message='Укажите дату')
    ])
    
    description = TextAreaField('Описание работ', validators=[
        DataRequired(message='Введите описание работ'),
        Length(min=10, max=2000, message='Описание должно быть от 10 до 2000 символов')
    ])
    
    # Сервис
    service_center = StringField('Сервисный центр', validators=[
        Optional(),
        Length(max=128)
    ])
    mechanic_name = StringField('Механик', validators=[
        Optional(),
        Length(max=128)
    ])
    
    # Стоимость (предварительная)
    parts_cost = DecimalField('Стоимость запчастей (₽)', validators=[
        Optional(),
        NumberRange(min=0, message='Стоимость не может быть отрицательной')
    ], default=0)
    labor_cost = DecimalField('Стоимость работ (₽)', validators=[
        Optional(),
        NumberRange(min=0, message='Стоимость не может быть отрицательной')
    ], default=0)
    
    # Приоритет
    is_urgent = BooleanField('Срочное')
    
    # Примечания
    notes = TextAreaField('Примечания', validators=[
        Optional(),
        Length(max=2000)
    ])
    
    submit = SubmitField('Сохранить')
    
    def __init__(self, *args, **kwargs):
        super(MaintenanceForm, self).__init__(*args, **kwargs)
        
        # Заполнение списка ТС
        vehicles = Vehicle.query.filter(
            Vehicle.status != VehicleStatus.DECOMMISSIONED
        ).order_by(Vehicle.registration_number).all()
        self.vehicle_id.choices = [(0, '-- Выберите ТС --')] + [
            (v.id, v.display_name) for v in vehicles
        ]
        
        # Типы обслуживания
        self.maintenance_type.choices = [
            (t.value, t.get_display_name()) for t in MaintenanceType
        ]
    
    def validate_vehicle_id(self, field):
        """Проверка выбора ТС"""
        if field.data == 0:
            raise ValidationError('Выберите транспортное средство')
        vehicle = Vehicle.query.get(field.data)
        if not vehicle:
            raise ValidationError('Транспортное средство не найдено')
    
    def validate_scheduled_date(self, field):
        """Проверка даты"""
        if field.data < date.today():
            # Разрешаем прошлые даты для ретроспективного ввода
            pass


class MaintenanceCompleteForm(FlaskForm):
    """Форма завершения ТО"""
    
    completion_date = DateField('Дата завершения', validators=[
        DataRequired(message='Укажите дату завершения')
    ])
    
    mileage_at_service = IntegerField('Пробег при обслуживании (км)', validators=[
        DataRequired(message='Укажите пробег'),
        NumberRange(min=0, max=10000000, message='Некорректный пробег')
    ])
    
    work_performed = TextAreaField('Выполненные работы', validators=[
        DataRequired(message='Опишите выполненные работы'),
        Length(min=10, max=2000)
    ])
    
    parts_used = TextAreaField('Использованные запчасти', validators=[
        Optional(),
        Length(max=2000)
    ])
    
    parts_cost = DecimalField('Стоимость запчастей (₽)', validators=[
        DataRequired(message='Укажите стоимость запчастей'),
        NumberRange(min=0)
    ])
    
    labor_cost = DecimalField('Стоимость работ (₽)', validators=[
        DataRequired(message='Укажите стоимость работ'),
        NumberRange(min=0)
    ])
    
    warranty_months = IntegerField('Гарантия (месяцев)', validators=[
        Optional(),
        NumberRange(min=0, max=60)
    ], default=0)
    
    warranty_km = IntegerField('Гарантия (км)', validators=[
        Optional(),
        NumberRange(min=0, max=100000)
    ], default=0)
    
    next_service_km = IntegerField('Следующее ТО через (км)', validators=[
        Optional(),
        NumberRange(min=1000, max=100000)
    ])
    
    next_service_date = DateField('Следующее ТО не позднее', validators=[
        Optional()
    ])
    
    notes = TextAreaField('Примечания', validators=[
        Optional(),
        Length(max=2000)
    ])
    
    submit = SubmitField('Завершить ТО')
    
    def validate_completion_date(self, field):
        """Проверка даты завершения"""
        if field.data > date.today():
            raise ValidationError('Дата завершения не может быть в будущем')


class MaintenanceFilterForm(FlaskForm):
    """Форма фильтрации записей ТО"""
    
    vehicle_id = SelectField('Транспортное средство', coerce=int, validators=[Optional()])
    maintenance_type = SelectField('Тип', validators=[Optional()])
    status = SelectField('Статус', validators=[Optional()])
    date_from = DateField('С', validators=[Optional()])
    date_to = DateField('По', validators=[Optional()])
    is_urgent = SelectField('Срочность', choices=[
        ('', 'Все'),
        ('yes', 'Срочные'),
        ('no', 'Обычные')
    ], validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        super(MaintenanceFilterForm, self).__init__(*args, **kwargs)
        
        vehicles = Vehicle.query.order_by(Vehicle.registration_number).all()
        self.vehicle_id.choices = [(0, 'Все ТС')] + [
            (v.id, v.display_name) for v in vehicles
        ]
        
        self.maintenance_type.choices = [('', 'Все типы')] + [
            (t.value, t.get_display_name()) for t in MaintenanceType
        ]
        
        self.status.choices = [('', 'Все статусы')] + [
            (s.value, s.get_display_name()) for s in MaintenanceStatus
        ]
