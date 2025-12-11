"""
Формы для пользователей
"""
from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField, BooleanField, 
                     SubmitField)
from wtforms.validators import DataRequired, Email, Length, Optional, ValidationError, Regexp, EqualTo

from app.models.user import User, UserRole


class UserForm(FlaskForm):
    """Форма создания пользователя"""
    
    username = StringField('Логин', validators=[
        DataRequired(message='Введите логин'),
        Length(min=3, max=64, message='Логин должен быть от 3 до 64 символов'),
        Regexp('^[A-Za-z][A-Za-z0-9_.]*$', message='Логин должен начинаться с буквы и содержать только буквы, цифры, точки и подчёркивания')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Введите email'),
        Email(message='Некорректный формат email'),
        Length(max=120)
    ])
    
    first_name = StringField('Имя', validators=[
        DataRequired(message='Введите имя'),
        Length(min=2, max=64)
    ])
    
    last_name = StringField('Фамилия', validators=[
        DataRequired(message='Введите фамилию'),
        Length(min=2, max=64)
    ])
    
    patronymic = StringField('Отчество', validators=[
        Optional(),
        Length(max=64)
    ])
    
    phone = StringField('Телефон', validators=[
        Optional(),
        Length(max=20),
        Regexp('^[+]?[0-9() -]*$', message='Некорректный формат телефона')
    ])
    
    role = SelectField('Роль', validators=[
        DataRequired(message='Выберите роль')
    ])
    
    password = PasswordField('Пароль', validators=[
        DataRequired(message='Введите пароль'),
        Length(min=8, max=128, message='Пароль должен быть минимум 8 символов')
    ])
    
    password2 = PasswordField('Подтвердите пароль', validators=[
        DataRequired(message='Подтвердите пароль'),
        EqualTo('password', message='Пароли не совпадают')
    ])
    
    email_notifications = BooleanField('Email-уведомления', default=True)
    
    is_active = BooleanField('Активен', default=True)
    
    submit = SubmitField('Создать')
    
    def __init__(self, *args, **kwargs):
        super(UserForm, self).__init__(*args, **kwargs)
        self.role.choices = [(r.value, r.get_display_name()) for r in UserRole]
    
    def validate_username(self, field):
        """Проверка уникальности логина"""
        user = User.query.filter_by(username=field.data).first()
        if user:
            raise ValidationError('Этот логин уже занят')
    
    def validate_email(self, field):
        """Проверка уникальности email"""
        user = User.query.filter_by(email=field.data.lower()).first()
        if user:
            raise ValidationError('Этот email уже зарегистрирован')
    
    def validate_password(self, field):
        """Проверка сложности пароля"""
        password = field.data
        errors = []
        
        if not any(c.isupper() for c in password):
            errors.append('заглавную букву')
        if not any(c.islower() for c in password):
            errors.append('строчную букву')
        if not any(c.isdigit() for c in password):
            errors.append('цифру')
        if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password):
            errors.append('спецсимвол (!@#$%^&*)')
        
        if errors:
            raise ValidationError(f'Пароль должен содержать: {", ".join(errors)}')


class UserEditForm(FlaskForm):
    """Форма редактирования пользователя"""
    
    username = StringField('Логин', validators=[
        DataRequired(message='Введите логин'),
        Length(min=3, max=64),
        Regexp('^[A-Za-z][A-Za-z0-9_.]*$', message='Логин должен начинаться с буквы')
    ])
    
    email = StringField('Email', validators=[
        DataRequired(message='Введите email'),
        Email(message='Некорректный формат email'),
        Length(max=120)
    ])
    
    first_name = StringField('Имя', validators=[
        DataRequired(message='Введите имя'),
        Length(min=2, max=64)
    ])
    
    last_name = StringField('Фамилия', validators=[
        DataRequired(message='Введите фамилию'),
        Length(min=2, max=64)
    ])
    
    patronymic = StringField('Отчество', validators=[
        Optional(),
        Length(max=64)
    ])
    
    phone = StringField('Телефон', validators=[
        Optional(),
        Length(max=20),
        Regexp('^[+]?[0-9() -]*$', message='Некорректный формат телефона')
    ])
    
    role = SelectField('Роль', validators=[
        DataRequired(message='Выберите роль')
    ])
    
    email_notifications = BooleanField('Email-уведомления')
    
    is_active = BooleanField('Активен')
    
    submit = SubmitField('Сохранить')
    
    def __init__(self, original_user=None, *args, **kwargs):
        super(UserEditForm, self).__init__(*args, **kwargs)
        self.original_user = original_user
        self.role.choices = [(r.value, r.get_display_name()) for r in UserRole]
    
    def validate_username(self, field):
        """Проверка уникальности логина"""
        user = User.query.filter_by(username=field.data).first()
        if user and (not self.original_user or user.id != self.original_user.id):
            raise ValidationError('Этот логин уже занят')
    
    def validate_email(self, field):
        """Проверка уникальности email"""
        user = User.query.filter_by(email=field.data.lower()).first()
        if user and (not self.original_user or user.id != self.original_user.id):
            raise ValidationError('Этот email уже зарегистрирован')


class ProfileForm(FlaskForm):
    """Форма профиля пользователя"""
    
    email = StringField('Email', validators=[
        DataRequired(message='Введите email'),
        Email(message='Некорректный формат email'),
        Length(max=120)
    ])
    
    first_name = StringField('Имя', validators=[
        DataRequired(message='Введите имя'),
        Length(min=2, max=64)
    ])
    
    last_name = StringField('Фамилия', validators=[
        DataRequired(message='Введите фамилию'),
        Length(min=2, max=64)
    ])
    
    patronymic = StringField('Отчество', validators=[
        Optional(),
        Length(max=64)
    ])
    
    phone = StringField('Телефон', validators=[
        Optional(),
        Length(max=20)
    ])
    
    email_notifications = BooleanField('Получать email-уведомления')
    
    submit = SubmitField('Сохранить')
    
    def __init__(self, original_user=None, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        self.original_user = original_user
    
    def validate_email(self, field):
        """Проверка уникальности email"""
        user = User.query.filter_by(email=field.data.lower()).first()
        if user and (not self.original_user or user.id != self.original_user.id):
            raise ValidationError('Этот email уже зарегистрирован')
