"""
Маршруты аутентификации
"""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from urllib.parse import urlparse

from app import db
from app.forms.auth import LoginForm, ChangePasswordForm
from app.models.user import User
from app.models.audit import AuditLog, AuditAction

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user is None or not user.check_password(form.password.data):
            flash('Неверный логин или пароль', 'danger')
            return render_template('auth/login.html', form=form)
        
        if not user.is_active:
            flash('Учётная запись деактивирована. Обратитесь к администратору.', 'warning')
            return render_template('auth/login.html', form=form)
        
        login_user(user, remember=form.remember_me.data)
        user.update_last_login()
        
        # Аудит входа
        AuditLog.log(
            user=user,
            action=AuditAction.LOGIN,
            entity_type='session',
            description='Вход в систему',
            request=request
        )
        
        flash(f'Добро пожаловать, {user.first_name}!', 'success')
        
        next_page = request.args.get('next')
        if not next_page or urlparse(next_page).netloc != '':
            next_page = url_for('main.dashboard')
        
        return redirect(next_page)
    
    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """Выход из системы"""
    AuditLog.log(
        user=current_user,
        action=AuditAction.LOGOUT,
        entity_type='session',
        description='Выход из системы',
        request=request
    )
    
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Смена пароля"""
    form = ChangePasswordForm()
    
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash('Неверный текущий пароль', 'danger')
            return render_template('auth/change_password.html', form=form)
        
        current_user.set_password(form.new_password.data)
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.UPDATE,
            entity_type='user',
            entity_id=current_user.id,
            entity_name=current_user.username,
            description='Смена пароля',
            request=request
        )
        
        flash('Пароль успешно изменён', 'success')
        return redirect(url_for('main.dashboard'))
    
    return render_template('auth/change_password.html', form=form)
