"""
Главные маршруты приложения
"""
from datetime import date, timedelta
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

from app.services.vehicle_service import VehicleService
from app.services.maintenance_service import MaintenanceService
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceStatus
from app.models.mileage import MileageRecord

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Главная страница"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Панель управления"""
    # Статистика автопарка
    fleet_stats = VehicleService.get_fleet_statistics()
    
    # Предстоящее ТО
    upcoming_maintenance = MaintenanceService.get_upcoming_maintenance(days=14)
    
    # Просроченное ТО
    overdue_maintenance = MaintenanceService.get_overdue_maintenance()
    
    # ТС, требующие ТО
    vehicles_needing_maintenance = MaintenanceService.get_vehicles_needing_maintenance()
    
    # ТС с предупреждением о ТО
    vehicles_with_warning = MaintenanceService.get_vehicles_with_maintenance_warning()
    
    # Прогноз ТО
    predictions = VehicleService.predict_maintenance_dates()[:10]
    
    # Последние записи пробега
    recent_mileage = MileageRecord.query.order_by(
        MileageRecord.created_at.desc()
    ).limit(5).all()
    
    # Статистика ТО за текущий месяц
    month_start = date.today().replace(day=1)
    maintenance_stats = MaintenanceService.get_maintenance_statistics(
        start_date=month_start,
        end_date=date.today()
    )
    
    return render_template('main/dashboard.html',
        fleet_stats=fleet_stats,
        upcoming_maintenance=upcoming_maintenance,
        overdue_maintenance=overdue_maintenance,
        vehicles_needing_maintenance=vehicles_needing_maintenance,
        vehicles_with_warning=vehicles_with_warning,
        predictions=predictions,
        recent_mileage=recent_mileage,
        maintenance_stats=maintenance_stats
    )


@main_bp.route('/profile')
@login_required
def profile():
    """Профиль пользователя"""
    from app.forms.user import ProfileForm
    from app.models.audit import AuditLog
    
    form = ProfileForm(original_user=current_user, obj=current_user)
    
    # Последние действия пользователя
    recent_actions = AuditLog.query.filter_by(
        user_id=current_user.id
    ).order_by(AuditLog.created_at.desc()).limit(20).all()
    
    return render_template('main/profile.html', 
                          form=form, 
                          recent_actions=recent_actions)


@main_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    """Обновление профиля"""
    from flask import flash, request
    from app import db
    from app.forms.user import ProfileForm
    from app.models.audit import AuditLog, AuditAction
    
    form = ProfileForm(original_user=current_user)
    
    if form.validate_on_submit():
        current_user.email = form.email.data.lower()
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.patronymic = form.patronymic.data
        current_user.phone = form.phone.data
        current_user.email_notifications = form.email_notifications.data
        
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.UPDATE,
            entity_type='user',
            entity_id=current_user.id,
            entity_name=current_user.username,
            description='Обновление профиля',
            request=request
        )
        
        flash('Профиль успешно обновлён', 'success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{error}', 'danger')
    
    return redirect(url_for('main.profile'))
