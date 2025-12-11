"""
Маршруты для транспортных средств
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user

from app import db
from app.forms.vehicle import VehicleForm, VehicleFilterForm
from app.models.vehicle import Vehicle, VehicleType, FuelType, VehicleStatus
from app.models.maintenance import Maintenance
from app.models.mileage import MileageRecord
from app.services.vehicle_service import VehicleService
from app.models.audit import AuditLog, AuditAction

vehicles_bp = Blueprint('vehicles', __name__)


def require_edit_permission():
    """Проверка прав на редактирование"""
    if not current_user.can_edit():
        abort(403)


def require_delete_permission():
    """Проверка прав на удаление"""
    if not current_user.can_delete():
        abort(403)


@vehicles_bp.route('/')
@login_required
def index():
    """Список транспортных средств"""
    form = VehicleFilterForm(request.args)
    
    query = Vehicle.query
    
    # Фильтрация
    if form.search.data:
        search = f'%{form.search.data}%'
        query = query.filter(
            db.or_(
                Vehicle.registration_number.ilike(search),
                Vehicle.brand.ilike(search),
                Vehicle.model.ilike(search),
                Vehicle.vin.ilike(search)
            )
        )
    
    if form.vehicle_type.data:
        query = query.filter(Vehicle.vehicle_type == VehicleType(form.vehicle_type.data))
    
    if form.fuel_type.data:
        query = query.filter(Vehicle.fuel_type == FuelType(form.fuel_type.data))
    
    if form.status.data:
        query = query.filter(Vehicle.status == VehicleStatus(form.status.data))
    
    # Фильтр по подразделению убран (используется связь)
    
    vehicles = query.order_by(Vehicle.registration_number).all()
    
    # Фильтр по необходимости ТО
    if form.needs_maintenance.data == 'yes':
        vehicles = [v for v in vehicles if v.needs_maintenance or v.maintenance_warning]
    elif form.needs_maintenance.data == 'no':
        vehicles = [v for v in vehicles if not v.needs_maintenance and not v.maintenance_warning]
    
    return render_template('vehicles/index.html', vehicles=vehicles, form=form)


@vehicles_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Создание нового ТС"""
    require_edit_permission()
    
    form = VehicleForm()
    
    if form.validate_on_submit():
        data = {
            'registration_number': form.registration_number.data,
            'vin': form.vin.data,
            'brand': form.brand.data,
            'model': form.model.data,
            'year': form.year.data,
            'color': form.color.data,
            'vehicle_type': form.vehicle_type.data,
            'fuel_type': form.fuel_type.data,
            'status': form.status.data,
            'engine_volume': form.engine_volume.data,
            'engine_power': form.engine_power.data,
            'fuel_consumption': form.fuel_consumption.data,
            'current_mileage': form.current_mileage.data,
            'initial_mileage': form.initial_mileage.data,
            'insurance_number': form.insurance_number.data,
            'insurance_expires': form.insurance_expires.data,
            'tech_inspection_expires': form.tech_inspection_expires.data,
            'last_maintenance_date': form.last_maintenance_date.data,
            'last_maintenance_mileage': form.last_maintenance_mileage.data,
            'maintenance_interval_km': form.maintenance_interval_km.data,
            'maintenance_interval_months': form.maintenance_interval_months.data,
            'purchase_date': form.purchase_date.data,
            'purchase_price': form.purchase_price.data,
            'responsible_user_id': form.responsible_user_id.data if form.responsible_user_id.data else None,
            'department_id': form.department_id.data if form.department_id.data else None,
            'notes': form.notes.data
        }
        
        vehicle = VehicleService.create_vehicle(data, user=current_user, request=request)
        
        flash(f'Транспортное средство {vehicle.display_name} успешно добавлено', 'success')
        return redirect(url_for('vehicles.view', id=vehicle.id))
    
    return render_template('vehicles/form.html', form=form, title='Добавить ТС')


@vehicles_bp.route('/<int:id>')
@login_required
def view(id):
    """Просмотр ТС"""
    vehicle = Vehicle.query.get_or_404(id)
    
    # История ТО
    maintenance_history = vehicle.maintenance_records.order_by(
        Maintenance.scheduled_date.desc()
    ).limit(10).all()
    
    # История пробега
    mileage_history = vehicle.mileage_records.order_by(
        MileageRecord.record_date.desc()
    ).limit(30).all()
    
    # Прогноз следующего ТО
    predicted_date = vehicle.predict_next_maintenance_date()
    
    return render_template('vehicles/view.html',
        vehicle=vehicle,
        maintenance_history=maintenance_history,
        mileage_history=mileage_history,
        predicted_date=predicted_date
    )


@vehicles_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    """Редактирование ТС"""
    require_edit_permission()
    
    vehicle = Vehicle.query.get_or_404(id)
    form = VehicleForm(original_vehicle=vehicle, obj=vehicle)
    
    if form.validate_on_submit():
        data = {
            'registration_number': form.registration_number.data,
            'vin': form.vin.data,
            'brand': form.brand.data,
            'model': form.model.data,
            'year': form.year.data,
            'color': form.color.data,
            'vehicle_type': form.vehicle_type.data,
            'fuel_type': form.fuel_type.data,
            'status': form.status.data,
            'engine_volume': form.engine_volume.data,
            'engine_power': form.engine_power.data,
            'fuel_consumption': form.fuel_consumption.data,
            'current_mileage': form.current_mileage.data,
            'insurance_number': form.insurance_number.data,
            'insurance_expires': form.insurance_expires.data,
            'tech_inspection_expires': form.tech_inspection_expires.data,
            'last_maintenance_date': form.last_maintenance_date.data,
            'last_maintenance_mileage': form.last_maintenance_mileage.data,
            'maintenance_interval_km': form.maintenance_interval_km.data,
            'maintenance_interval_months': form.maintenance_interval_months.data,
            'purchase_date': form.purchase_date.data,
            'purchase_price': form.purchase_price.data,
            'responsible_user_id': form.responsible_user_id.data if form.responsible_user_id.data else None,
            'department_id': form.department_id.data if form.department_id.data else None,
            'notes': form.notes.data
        }
        
        VehicleService.update_vehicle(vehicle, data, user=current_user, request=request)
        
        flash('Данные успешно обновлены', 'success')
        return redirect(url_for('vehicles.view', id=vehicle.id))
    
    # Заполнение формы значениями enum
    if request.method == 'GET':
        form.vehicle_type.data = vehicle.vehicle_type.value
        form.fuel_type.data = vehicle.fuel_type.value
        form.status.data = vehicle.status.value
    
    return render_template('vehicles/form.html', form=form, vehicle=vehicle, title='Редактировать ТС')


@vehicles_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    """Удаление ТС"""
    require_delete_permission()
    
    vehicle = Vehicle.query.get_or_404(id)
    vehicle_name = vehicle.display_name
    
    VehicleService.delete_vehicle(vehicle, user=current_user, request=request)
    
    flash(f'Транспортное средство {vehicle_name} удалено', 'success')
    return redirect(url_for('vehicles.index'))


@vehicles_bp.route('/<int:id>/decommission', methods=['POST'])
@login_required
def decommission(id):
    """Списание ТС"""
    require_delete_permission()
    
    vehicle = Vehicle.query.get_or_404(id)
    
    VehicleService.decommission_vehicle(vehicle, user=current_user, request=request)
    
    flash(f'Транспортное средство {vehicle.display_name} списано', 'success')
    return redirect(url_for('vehicles.view', id=vehicle.id))
