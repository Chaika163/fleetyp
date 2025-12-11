"""
Маршруты для записей пробега
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user

from app import db
from app.forms.mileage import MileageForm, MileageFilterForm
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.mileage import MileageRecord
from app.services.vehicle_service import VehicleService
from app.models.audit import AuditLog, AuditAction

mileage_bp = Blueprint('mileage', __name__)


def require_edit_permission():
    if not current_user.can_edit():
        abort(403)


@mileage_bp.route('/')
@login_required
def index():
    """Список записей пробега"""
    form = MileageFilterForm(request.args)
    
    query = MileageRecord.query
    
    if form.vehicle_id.data and form.vehicle_id.data != 0:
        query = query.filter(MileageRecord.vehicle_id == form.vehicle_id.data)
    
    if form.date_from.data:
        query = query.filter(MileageRecord.record_date >= form.date_from.data)
    
    if form.date_to.data:
        query = query.filter(MileageRecord.record_date <= form.date_to.data)
    
    if form.driver_name.data:
        query = query.filter(MileageRecord.driver_name.ilike(f'%{form.driver_name.data}%'))
    
    records = query.order_by(MileageRecord.record_date.desc()).limit(500).all()
    
    return render_template('mileage/index.html', records=records, form=form)


@mileage_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Создание записи пробега"""
    require_edit_permission()
    
    form = MileageForm()
    
    # Предзаполнение ТС
    vehicle_id = request.args.get('vehicle_id', type=int)
    if vehicle_id and request.method == 'GET':
        form.vehicle_id.data = vehicle_id
    
    if form.validate_on_submit():
        vehicle = Vehicle.query.get(form.vehicle_id.data)
        
        record = VehicleService.record_mileage(
            vehicle=vehicle,
            record_date=form.record_date.data,
            mileage=form.mileage.data,
            fuel_consumed=form.fuel_consumed.data,
            fuel_cost=form.fuel_cost.data,
            driver_name=form.driver_name.data,
            route_description=form.route_description.data,
            notes=form.notes.data,
            user=current_user,
            request=request
        )
        
        flash(f'Запись пробега добавлена. Текущий пробег: {vehicle.current_mileage:,} км', 'success')
        return redirect(url_for('mileage.index'))
    
    vehicles = Vehicle.query.filter(Vehicle.status != VehicleStatus.DECOMMISSIONED).all()
    return render_template('mileage/form.html', form=form, title='Добавить запись пробега', vehicles=vehicles)


@mileage_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    """Редактирование записи пробега"""
    require_edit_permission()
    
    record = MileageRecord.query.get_or_404(id)
    form = MileageForm(original_record=record, obj=record)
    
    if form.validate_on_submit():
        old_mileage = record.mileage
        
        record.vehicle_id = form.vehicle_id.data
        record.record_date = form.record_date.data
        record.mileage = form.mileage.data
        record.fuel_consumed = form.fuel_consumed.data
        record.fuel_cost = form.fuel_cost.data
        record.driver_name = form.driver_name.data
        record.route_description = form.route_description.data
        record.notes = form.notes.data
        
        # Обновляем пробег ТС, если запись с максимальным пробегом
        vehicle = Vehicle.query.get(form.vehicle_id.data)
        max_record = MileageRecord.query.filter_by(
            vehicle_id=vehicle.id
        ).order_by(MileageRecord.mileage.desc()).first()
        
        if max_record and max_record.id == record.id:
            vehicle.current_mileage = form.mileage.data
        
        db.session.commit()
        
        AuditLog.log(
            user=current_user,
            action=AuditAction.UPDATE,
            entity_type='mileage',
            entity_id=record.id,
            entity_name=f'{vehicle.registration_number} - {record.record_date}',
            description=f'Обновлена запись пробега',
            old_values={'mileage': old_mileage},
            new_values={'mileage': record.mileage},
            request=request
        )
        
        flash('Запись пробега обновлена', 'success')
        return redirect(url_for('mileage.index'))
    
    vehicles = Vehicle.query.filter(Vehicle.status != VehicleStatus.DECOMMISSIONED).all()
    return render_template('mileage/form.html', form=form, record=record, title='Редактировать запись', vehicles=vehicles)


@mileage_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    """Удаление записи пробега"""
    if not current_user.can_delete():
        abort(403)
    
    record = MileageRecord.query.get_or_404(id)
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.DELETE,
        entity_type='mileage',
        entity_id=record.id,
        entity_name=f'{record.vehicle.registration_number} - {record.record_date}',
        description=f'Удалена запись пробега {record.mileage:,} км',
        request=request
    )
    
    db.session.delete(record)
    db.session.commit()
    
    flash('Запись пробега удалена', 'success')
    return redirect(url_for('mileage.index'))
