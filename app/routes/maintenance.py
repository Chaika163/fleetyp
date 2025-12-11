"""
Маршруты для технического обслуживания
"""
from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user

from app import db
from app.forms.maintenance import MaintenanceForm, MaintenanceCompleteForm, MaintenanceFilterForm
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceType, MaintenanceStatus
from app.services.maintenance_service import MaintenanceService
from app.services.notification_service import NotificationService
from app.models.audit import AuditLog, AuditAction

maintenance_bp = Blueprint('maintenance', __name__)


def require_edit_permission():
    if not current_user.can_edit():
        abort(403)


@maintenance_bp.route('/')
@login_required
def index():
    """Список записей ТО"""
    form = MaintenanceFilterForm(request.args)
    
    query = Maintenance.query
    
    # Фильтрация
    if form.vehicle_id.data and form.vehicle_id.data != 0:
        query = query.filter(Maintenance.vehicle_id == form.vehicle_id.data)
    
    if form.maintenance_type.data:
        query = query.filter(Maintenance.maintenance_type == MaintenanceType(form.maintenance_type.data))
    
    if form.status.data:
        query = query.filter(Maintenance.status == MaintenanceStatus(form.status.data))
    
    if form.date_from.data:
        query = query.filter(Maintenance.scheduled_date >= form.date_from.data)
    
    if form.date_to.data:
        query = query.filter(Maintenance.scheduled_date <= form.date_to.data)
    
    if form.is_urgent.data == 'yes':
        query = query.filter(Maintenance.is_urgent == True)
    elif form.is_urgent.data == 'no':
        query = query.filter(Maintenance.is_urgent == False)
    
    records = query.order_by(Maintenance.scheduled_date.desc()).all()
    
    # Статистика
    stats = {
        'total': len(records),
        'planned': len([r for r in records if r.status == MaintenanceStatus.PLANNED]),
        'in_progress': len([r for r in records if r.status == MaintenanceStatus.IN_PROGRESS]),
        'completed': len([r for r in records if r.status == MaintenanceStatus.COMPLETED]),
        'overdue': len([r for r in records if r.is_overdue])
    }
    
    return render_template('maintenance/index.html', records=records, form=form, stats=stats)


@maintenance_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Создание записи ТО"""
    require_edit_permission()
    
    form = MaintenanceForm()
    
    # Предзаполнение ТС из параметра
    vehicle_id = request.args.get('vehicle_id', type=int)
    if vehicle_id and request.method == 'GET':
        form.vehicle_id.data = vehicle_id
    
    if form.validate_on_submit():
        maintenance = Maintenance(
            vehicle_id=form.vehicle_id.data,
            maintenance_type=MaintenanceType(form.maintenance_type.data),
            status=MaintenanceStatus.PLANNED,
            scheduled_date=form.scheduled_date.data,
            description=form.description.data,
            service_center=form.service_center.data,
            mechanic_name=form.mechanic_name.data,
            parts_cost=form.parts_cost.data,
            labor_cost=form.labor_cost.data,
            is_urgent=form.is_urgent.data,
            notes=form.notes.data,
            created_by_id=current_user.id
        )
        maintenance.calculate_total_cost()
        
        db.session.add(maintenance)
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.CREATE,
            entity_type='maintenance',
            entity_id=maintenance.id,
            entity_name=f'{maintenance.maintenance_type.get_display_name()} - {maintenance.vehicle.registration_number}',
            description=f'Создана запись ТО для {maintenance.vehicle.display_name}',
            request=request
        )
        
        flash('Запись ТО успешно создана', 'success')
        return redirect(url_for('maintenance.view', id=maintenance.id))
    
    return render_template('maintenance/form.html', form=form, title='Создать запись ТО')


@maintenance_bp.route('/<int:id>')
@login_required
def view(id):
    """Просмотр записи ТО"""
    maintenance = Maintenance.query.get_or_404(id)
    return render_template('maintenance/view.html', maintenance=maintenance)


@maintenance_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    """Редактирование записи ТО"""
    require_edit_permission()
    
    maintenance = Maintenance.query.get_or_404(id)
    
    if maintenance.status == MaintenanceStatus.COMPLETED:
        flash('Нельзя редактировать завершённое ТО', 'warning')
        return redirect(url_for('maintenance.view', id=id))
    
    form = MaintenanceForm(obj=maintenance)
    
    if form.validate_on_submit():
        maintenance.vehicle_id = form.vehicle_id.data
        maintenance.maintenance_type = MaintenanceType(form.maintenance_type.data)
        maintenance.scheduled_date = form.scheduled_date.data
        maintenance.description = form.description.data
        maintenance.service_center = form.service_center.data
        maintenance.mechanic_name = form.mechanic_name.data
        maintenance.parts_cost = form.parts_cost.data
        maintenance.labor_cost = form.labor_cost.data
        maintenance.is_urgent = form.is_urgent.data
        maintenance.notes = form.notes.data
        maintenance.calculate_total_cost()
        
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.UPDATE,
            entity_type='maintenance',
            entity_id=maintenance.id,
            entity_name=f'{maintenance.maintenance_type.get_display_name()}',
            description='Обновлена запись ТО',
            request=request
        )
        
        flash('Запись ТО обновлена', 'success')
        return redirect(url_for('maintenance.view', id=maintenance.id))
    
    if request.method == 'GET':
        form.maintenance_type.data = maintenance.maintenance_type.value
    
    return render_template('maintenance/form.html', form=form, maintenance=maintenance, title='Редактировать ТО')


@maintenance_bp.route('/<int:id>/start', methods=['POST'])
@login_required
def start(id):
    """Начало ТО"""
    require_edit_permission()
    
    maintenance = Maintenance.query.get_or_404(id)
    
    if maintenance.status != MaintenanceStatus.PLANNED:
        flash('Можно начать только запланированное ТО', 'warning')
        return redirect(url_for('maintenance.view', id=id))
    
    MaintenanceService.start_maintenance(maintenance, user=current_user, request=request)
    
    flash('ТО начато', 'success')
    return redirect(url_for('maintenance.view', id=id))


@maintenance_bp.route('/<int:id>/complete', methods=['GET', 'POST'])
@login_required
def complete(id):
    """Завершение ТО"""
    require_edit_permission()
    
    maintenance = Maintenance.query.get_or_404(id)
    
    if maintenance.status not in [MaintenanceStatus.PLANNED, MaintenanceStatus.IN_PROGRESS]:
        flash('Нельзя завершить это ТО', 'warning')
        return redirect(url_for('maintenance.view', id=id))
    
    form = MaintenanceCompleteForm()
    
    if form.validate_on_submit():
        MaintenanceService.complete_maintenance(
            maintenance=maintenance,
            mileage=form.mileage_at_service.data,
            work_performed=form.work_performed.data,
            parts_cost=form.parts_cost.data,
            labor_cost=form.labor_cost.data,
            completion_date=form.completion_date.data,
            user=current_user,
            request=request
        )
        
        maintenance.parts_used = form.parts_used.data
        maintenance.warranty_months = form.warranty_months.data
        maintenance.warranty_km = form.warranty_km.data
        maintenance.next_service_km = form.next_service_km.data
        maintenance.next_service_date = form.next_service_date.data
        maintenance.notes = form.notes.data
        
        db.session.commit()
        
        # Уведомление о завершении
        NotificationService.notify_maintenance_completed(maintenance)
        
        flash('ТО успешно завершено', 'success')
        return redirect(url_for('maintenance.view', id=id))
    
    # Предзаполнение
    if request.method == 'GET':
        form.completion_date.data = date.today()
        form.mileage_at_service.data = maintenance.vehicle.current_mileage
        form.parts_cost.data = maintenance.parts_cost or 0
        form.labor_cost.data = maintenance.labor_cost or 0
    
    return render_template('maintenance/complete.html', form=form, maintenance=maintenance)


@maintenance_bp.route('/<int:id>/cancel', methods=['POST'])
@login_required
def cancel(id):
    """Отмена ТО"""
    require_edit_permission()
    
    maintenance = Maintenance.query.get_or_404(id)
    
    if maintenance.status in [MaintenanceStatus.COMPLETED, MaintenanceStatus.CANCELLED]:
        flash('Нельзя отменить это ТО', 'warning')
        return redirect(url_for('maintenance.view', id=id))
    
    reason = request.form.get('reason', '')
    
    MaintenanceService.cancel_maintenance(maintenance, reason, user=current_user, request=request)
    
    flash('ТО отменено', 'success')
    return redirect(url_for('maintenance.view', id=id))


@maintenance_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    """Удаление записи ТО"""
    if not current_user.can_delete():
        abort(403)
    
    maintenance = Maintenance.query.get_or_404(id)
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.DELETE,
        entity_type='maintenance',
        entity_id=maintenance.id,
        entity_name=f'{maintenance.maintenance_type.get_display_name()}',
        description=f'Удалена запись ТО для {maintenance.vehicle.display_name}',
        request=request
    )
    
    db.session.delete(maintenance)
    db.session.commit()
    
    flash('Запись ТО удалена', 'success')
    return redirect(url_for('maintenance.index'))


@maintenance_bp.route('/calendar')
@login_required
def calendar():
    """Календарь ТО"""
    from datetime import timedelta
    today = date.today()
    
    # Получаем записи ТО за последние 3 месяца и будущие
    start_date = today - timedelta(days=90)
    records = Maintenance.query.filter(
        Maintenance.scheduled_date >= start_date
    ).all()
    
    # Формируем события для календаря
    events = []
    for record in records:
        if record.status == MaintenanceStatus.COMPLETED:
            color = '#28a745'  # success - завершено
        elif record.status == MaintenanceStatus.CANCELLED:
            color = '#6c757d'  # secondary - отменено
        elif record.status == MaintenanceStatus.IN_PROGRESS:
            color = '#17a2b8'  # info - в работе
        elif record.is_overdue:
            color = '#dc3545'  # danger - просрочено
        elif record.is_urgent:
            color = '#ffc107'  # warning - срочно
        else:
            color = '#007bff'  # primary - запланировано
        
        events.append({
            'id': record.id,
            'title': f'{record.vehicle.registration_number} - {record.maintenance_type.get_display_name()}',
            'start': record.scheduled_date.isoformat(),
            'end': (record.completion_date or record.scheduled_date).isoformat() if record.status == MaintenanceStatus.COMPLETED else None,
            'color': color,
            'url': url_for('maintenance.view', id=record.id)
        })
    
    # Добавляем прогнозируемые ТО для автомобилей, которым скоро потребуется обслуживание
    vehicles_needing_maintenance = Vehicle.query.filter(
        Vehicle.status != VehicleStatus.DECOMMISSIONED
    ).all()
    
    for vehicle in vehicles_needing_maintenance:
        # Проверяем, есть ли уже запланированное ТО
        has_planned = Maintenance.query.filter(
            Maintenance.vehicle_id == vehicle.id,
            Maintenance.status == MaintenanceStatus.PLANNED
        ).first()
        
        if not has_planned and (vehicle.needs_maintenance or vehicle.maintenance_warning):
            predicted_date = vehicle.predict_next_maintenance_date()
            if predicted_date:
                events.append({
                    'id': f'predicted_{vehicle.id}',
                    'title': f'{vehicle.registration_number} - Прогноз ТО',
                    'start': predicted_date.isoformat(),
                    'color': '#fd7e14',  # orange - прогноз
                    'url': url_for('vehicles.view', id=vehicle.id),
                    'className': 'predicted-event'
                })
    
    return render_template('maintenance/calendar.html', events=events)
