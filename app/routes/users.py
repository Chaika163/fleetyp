"""
Маршруты для управления пользователями
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user

from app import db
from app.forms.user import UserForm, UserEditForm
from app.models.user import User, UserRole
from app.models.audit import AuditLog, AuditAction

users_bp = Blueprint('users', __name__)


def require_admin():
    """Проверка прав администратора"""
    if not current_user.is_admin():
        abort(403)


@users_bp.route('/')
@login_required
def index():
    """Список пользователей"""
    require_admin()
    
    users = User.query.order_by(User.last_name, User.first_name).all()
    
    return render_template('users/index.html', users=users)


@users_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Создание пользователя"""
    require_admin()
    
    form = UserForm()
    
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data.lower(),
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            patronymic=form.patronymic.data,
            phone=form.phone.data,
            role=UserRole(form.role.data),
            email_notifications=form.email_notifications.data,
            is_active=form.is_active.data
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.CREATE,
            entity_type='user',
            entity_id=user.id,
            entity_name=user.username,
            description=f'Создан пользователь {user.full_name} ({user.role.get_display_name()})',
            request=request
        )
        
        flash(f'Пользователь {user.full_name} создан', 'success')
        return redirect(url_for('users.index'))
    
    return render_template('users/form.html', form=form, title='Создать пользователя')


@users_bp.route('/<int:id>')
@login_required
def view(id):
    """Просмотр пользователя"""
    require_admin()
    
    user = User.query.get_or_404(id)
    
    # Последние действия пользователя
    recent_actions = AuditLog.query.filter_by(
        user_id=user.id
    ).order_by(AuditLog.created_at.desc()).limit(20).all()
    
    return render_template('users/view.html', user=user, recent_actions=recent_actions)


@users_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    """Редактирование пользователя"""
    require_admin()
    
    user = User.query.get_or_404(id)
    form = UserEditForm(original_user=user, obj=user)
    
    if form.validate_on_submit():
        old_role = user.role.value
        
        user.username = form.username.data
        user.email = form.email.data.lower()
        user.first_name = form.first_name.data
        user.last_name = form.last_name.data
        user.patronymic = form.patronymic.data
        user.phone = form.phone.data
        user.role = UserRole(form.role.data)
        user.email_notifications = form.email_notifications.data
        user.is_active = form.is_active.data
        
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.UPDATE,
            entity_type='user',
            entity_id=user.id,
            entity_name=user.username,
            description=f'Обновлён пользователь {user.full_name}',
            old_values={'role': old_role},
            new_values={'role': user.role.value},
            request=request
        )
        
        flash('Данные пользователя обновлены', 'success')
        return redirect(url_for('users.view', id=user.id))
    
    if request.method == 'GET':
        form.role.data = user.role.value
    
    return render_template('users/form.html', form=form, user=user, title='Редактировать пользователя')


@users_bp.route('/<int:id>/toggle-active', methods=['POST'])
@login_required
def toggle_active(id):
    """Активация/деактивация пользователя"""
    require_admin()
    
    user = User.query.get_or_404(id)
    
    if user.id == current_user.id:
        flash('Нельзя деактивировать самого себя', 'danger')
        return redirect(url_for('users.view', id=id))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'активирован' if user.is_active else 'деактивирован'
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.UPDATE,
        entity_type='user',
        entity_id=user.id,
        entity_name=user.username,
        description=f'Пользователь {status}',
        request=request
    )
    
    flash(f'Пользователь {user.full_name} {status}', 'success')
    return redirect(url_for('users.view', id=id))


@users_bp.route('/<int:id>/reset-password', methods=['POST'])
@login_required
def reset_password(id):
    """Сброс пароля пользователя"""
    require_admin()
    
    user = User.query.get_or_404(id)
    new_password = request.form.get('new_password')
    
    if not new_password or len(new_password) < 6:
        flash('Пароль должен быть не менее 6 символов', 'danger')
        return redirect(url_for('users.edit', id=id))
    
    user.set_password(new_password)
    db.session.commit()
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.UPDATE,
        entity_type='user',
        entity_id=user.id,
        entity_name=user.username,
        description='Сброс пароля',
        request=request
    )
    
    flash(f'Пароль пользователя {user.full_name} изменён', 'success')
    return redirect(url_for('users.view', id=id))


@users_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    """Удаление пользователя"""
    require_admin()
    
    user = User.query.get_or_404(id)
    
    if user.id == current_user.id:
        flash('Нельзя удалить самого себя', 'danger')
        return redirect(url_for('users.index'))
    
    user_name = user.full_name
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.DELETE,
        entity_type='user',
        entity_id=user.id,
        entity_name=user.username,
        description=f'Удалён пользователь {user_name}',
        request=request
    )
    
    db.session.delete(user)
    db.session.commit()
    
    flash(f'Пользователь {user_name} удалён', 'success')
    return redirect(url_for('users.index'))
