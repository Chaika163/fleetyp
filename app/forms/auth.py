"""
Формы аутентификации
"""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError, Regexp

from app.models.user import User


class LoginForm(FlaskForm):
    """Форма входа"""
    username = StringField('Логин', validators=[
        DataRequired(message='Введите логин'),
        Length(min=3, max=64, message='Логин должен быть от 3 до 64 символов')
    ])
    password = PasswordField('Пароль', validators=[
        DataRequired(message='Введите пароль')
    ])
    remember_me = BooleanField('Запомнить меня')
    submit = SubmitField('Войти')


class RegistrationForm(FlaskForm):
    """Форма регистрации"""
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
        Length(min=2, max=64, message='Имя должно быть от 2 до 64 символов')
    ])
    last_name = StringField('Фамилия', validators=[
        DataRequired(message='Введите фамилию'),
        Length(min=2, max=64, message='Фамилия должна быть от 2 до 64 символов')
    ])
    patronymic = StringField('Отчество', validators=[
        Length(max=64)
    ])
    password = PasswordField('Пароль', validators=[
        DataRequired(message='Введите пароль'),
        Length(min=6, max=128, message='Пароль должен быть от 6 до 128 символов')
    ])
    password2 = PasswordField('Повторите пароль', validators=[
        DataRequired(message='Повторите пароль'),
        EqualTo('password', message='Пароли не совпадают')
    ])
    submit = SubmitField('Зарегистрироваться')
    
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


class ChangePasswordForm(FlaskForm):
    """Форма смены пароля"""
    current_password = PasswordField('Текущий пароль', validators=[
        DataRequired(message='Введите текущий пароль')
    ])
    new_password = PasswordField('Новый пароль', validators=[
        DataRequired(message='Введите новый пароль'),
        Length(min=6, max=128, message='Пароль должен быть от 6 до 128 символов')
    ])
    confirm_password = PasswordField('Подтвердите пароль', validators=[
        DataRequired(message='Подтвердите новый пароль'),
        EqualTo('new_password', message='Пароли не совпадают')
    ])
    submit = SubmitField('Изменить пароль')
