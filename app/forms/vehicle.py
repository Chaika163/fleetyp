"""
Формы для транспортных средств
"""
from datetime import date
from flask_wtf import FlaskForm
from wtforms import (StringField, IntegerField, FloatField, SelectField, 
                     TextAreaField, DateField, DecimalField, SubmitField)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError, Regexp

from app.models.vehicle import Vehicle, VehicleType, FuelType, VehicleStatus
from app.models.department import Department
from app.models.user import User


class VehicleForm(FlaskForm):
    """Форма создания/редактирования ТС"""
    
    # Основная информация
    # Формат российского госномера: А123АА 77 или А123АА 777
    # Допустимые буквы: А, В, Е, К, М, Н, О, Р, С, Т, У, Х
    registration_number = StringField('Госномер', validators=[
        DataRequired(message='Введите госномер'),
        Length(min=8, max=12, message='Госномер должен быть от 8 до 12 символов'),
        Regexp('^[АВЕКМНОРСТУХABEKMHOPCTYX][0-9]{3}[АВЕКМНОРСТУХABEKMHOPCTYX]{2} [0-9]{2,3}$', 
               flags=0, 
               message='Формат: А123АА 77 (буква, 3 цифры, 2 буквы, пробел, регион)')
    ])
    vin = StringField('VIN-номер', validators=[
        DataRequired(message='Введите VIN-номер'),
        Length(min=17, max=17, message='VIN должен содержать ровно 17 символов'),
        Regexp('^[A-HJ-NPR-Z0-9]+$', message='VIN содержит недопустимые символы')
    ])
    brand = StringField('Марка', validators=[
        DataRequired(message='Введите марку'),
        Length(min=2, max=64, message='Марка должна быть от 2 до 64 символов')
    ])
    model = StringField('Модель', validators=[
        DataRequired(message='Введите модель'),
        Length(min=1, max=64, message='Модель должна быть от 1 до 64 символов')
    ])
    year = IntegerField('Год выпуска', validators=[
        DataRequired(message='Введите год выпуска'),
        NumberRange(min=1900, max=2100, message='Некорректный год выпуска')
    ])
    color = StringField('Цвет', validators=[
        Optional(),
        Length(max=32)
    ])
    
    # Классификация
    vehicle_type = SelectField('Тип ТС', validators=[
        DataRequired(message='Выберите тип ТС')
    ])
    fuel_type = SelectField('Тип топлива', validators=[
        DataRequired(message='Выберите тип топлива')
    ])
    status = SelectField('Статус', validators=[
        DataRequired(message='Выберите статус')
    ])
    
    # Технические характеристики
    engine_volume = FloatField('Объем двигателя (л)', validators=[
        Optional(),
        NumberRange(min=0.1, max=20, message='Некорректный объем двигателя')
    ])
    engine_power = IntegerField('Мощность (л.с.)', validators=[
        Optional(),
        NumberRange(min=1, max=2000, message='Некорректная мощность')
    ])
    fuel_consumption = FloatField('Расход топлива (л/100км)', validators=[
        Optional(),
        NumberRange(min=0.1, max=100, message='Некорректный расход топлива')
    ])
    
    # Пробег
    current_mileage = IntegerField('Текущий пробег (км)', validators=[
        DataRequired(message='Введите текущий пробег'),
        NumberRange(min=0, max=10000000, message='Некорректный пробег')
    ])
    initial_mileage = IntegerField('Начальный пробег (км)', validators=[
        Optional(),
        NumberRange(min=0, max=10000000)
    ])
    
    # Документы
    insurance_number = StringField('Номер страховки', validators=[
        Optional(),
        Length(max=64)
    ])
    insurance_expires = DateField('Дата окончания страховки', validators=[
        Optional()
    ])
    tech_inspection_expires = DateField('Дата окончания техосмотра', validators=[
        Optional()
    ])
    
    # ТО
    last_maintenance_date = DateField('Дата последнего ТО', validators=[
        Optional()
    ])
    last_maintenance_mileage = IntegerField('Пробег при последнем ТО (км)', validators=[
        Optional(),
        NumberRange(min=0, max=10000000)
    ])
    maintenance_interval_km = IntegerField('Интервал ТО (км)', validators=[
        DataRequired(message='Введите интервал ТО'),
        NumberRange(min=1000, max=100000, message='Интервал должен быть от 1000 до 100000 км')
    ])
    maintenance_interval_months = IntegerField('Интервал ТО (месяцев)', validators=[
        DataRequired(message='Введите интервал ТО в месяцах'),
        NumberRange(min=1, max=24, message='Интервал должен быть от 1 до 24 месяцев')
    ])
    
    # Приобретение
    purchase_date = DateField('Дата приобретения', validators=[
        Optional()
    ])
    purchase_price = DecimalField('Стоимость приобретения (₽)', validators=[
        Optional(),
        NumberRange(min=0)
    ])
    
    # Ответственный и подразделение
    responsible_user_id = SelectField('Ответственный', coerce=int, validators=[Optional()])
    department_id = SelectField('Подразделение', coerce=int, validators=[Optional()])
    
    # Примечания
    notes = TextAreaField('Примечания', validators=[
        Optional(),
        Length(max=2000)
    ])
    
    submit = SubmitField('Сохранить')
    
    def __init__(self, *args, **kwargs):
        self.original_vehicle = kwargs.pop('original_vehicle', None)
        super(VehicleForm, self).__init__(*args, **kwargs)
        
        # Заполнение выбора типов
        self.vehicle_type.choices = [(t.value, t.get_display_name()) for t in VehicleType]
        self.fuel_type.choices = [(f.value, f.get_display_name()) for f in FuelType]
        self.status.choices = [(s.value, s.get_display_name()) for s in VehicleStatus]
        
        # Заполнение списка подразделений и пользователей
        departments = Department.query.filter_by(is_active=True).order_by(Department.name).all()
        self.department_id.choices = [(0, '-- Не выбрано --')] + [(d.id, d.name) for d in departments]
        
        users = User.query.filter_by(is_active=True).order_by(User.last_name).all()
        self.responsible_user_id.choices = [(0, '-- Не выбрано --')] + [(u.id, u.full_name) for u in users]
    
    def validate_registration_number(self, field):
        """Проверка уникальности госномера"""
        vehicle = Vehicle.query.filter_by(registration_number=field.data.upper()).first()
        if vehicle:
            if not self.original_vehicle or vehicle.id != self.original_vehicle.id:
                raise ValidationError('Этот госномер уже зарегистрирован')
    
    def validate_vin(self, field):
        """Проверка уникальности VIN"""
        vehicle = Vehicle.query.filter_by(vin=field.data.upper()).first()
        if vehicle:
            if not self.original_vehicle or vehicle.id != self.original_vehicle.id:
                raise ValidationError('Этот VIN уже зарегистрирован')
    
    def validate_year(self, field):
        """Проверка года выпуска"""
        if field.data > date.today().year + 1:
            raise ValidationError('Год выпуска не может быть в будущем')
    
    def validate_current_mileage(self, field):
        """Проверка пробега"""
        if self.initial_mileage.data and field.data < self.initial_mileage.data:
            raise ValidationError('Текущий пробег не может быть меньше начального')


class VehicleFilterForm(FlaskForm):
    """Форма фильтрации ТС"""
    search = StringField('Поиск', validators=[Optional()])
    vehicle_type = SelectField('Тип', validators=[Optional()])
    fuel_type = SelectField('Топливо', validators=[Optional()])
    status = SelectField('Статус', validators=[Optional()])
    department = StringField('Подразделение', validators=[Optional()])
    needs_maintenance = SelectField('Требует ТО', choices=[
        ('', 'Все'),
        ('yes', 'Да'),
        ('no', 'Нет')
    ], validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        super(VehicleFilterForm, self).__init__(*args, **kwargs)
        
        self.vehicle_type.choices = [('', 'Все типы')] + [(t.value, t.get_display_name()) for t in VehicleType]
        self.fuel_type.choices = [('', 'Все виды')] + [(f.value, f.get_display_name()) for f in FuelType]
        self.status.choices = [('', 'Все статусы')] + [(s.value, s.get_display_name()) for s in VehicleStatus]
