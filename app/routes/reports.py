"""
Маршруты для отчётов
"""
from datetime import date, timedelta
from flask import Blueprint, render_template, request, send_file, flash
from flask_login import login_required, current_user

from app.services.report_service import ReportService
from app.services.vehicle_service import VehicleService
from app.services.maintenance_service import MaintenanceService
from app.models.vehicle import Vehicle
from app.models.audit import AuditLog, AuditAction

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/')
@login_required
def index():
    """Главная страница отчётов"""
    return render_template('reports/index.html')


@reports_bp.route('/fleet')
@login_required
def fleet():
    """Отчёт по автопарку"""
    # Параметры периода
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = date.fromisoformat(start_date)
    else:
        start_date = date.today().replace(day=1)
    
    if end_date:
        end_date = date.fromisoformat(end_date)
    else:
        end_date = date.today()
    
    report = ReportService.get_fleet_report(start_date, end_date)
    fleet_stats = VehicleService.get_fleet_statistics()
    
    return render_template('reports/fleet.html',
        report=report,
        fleet_stats=fleet_stats,
        start_date=start_date,
        end_date=end_date
    )


@reports_bp.route('/vehicle/<int:id>')
@login_required
def vehicle(id):
    """Отчёт по ТС"""
    vehicle = Vehicle.query.get_or_404(id)
    
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = date.fromisoformat(start_date)
    else:
        start_date = date.today() - timedelta(days=365)
    
    if end_date:
        end_date = date.fromisoformat(end_date)
    else:
        end_date = date.today()
    
    report = ReportService.get_vehicle_report(id, start_date, end_date)
    
    return render_template('reports/vehicle.html',
        vehicle=vehicle,
        report=report,
        start_date=start_date,
        end_date=end_date
    )


@reports_bp.route('/maintenance')
@login_required
def maintenance():
    """Отчёт по ТО"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = date.fromisoformat(start_date)
    else:
        start_date = date.today().replace(day=1) - timedelta(days=90)
    
    if end_date:
        end_date = date.fromisoformat(end_date)
    else:
        end_date = date.today()
    
    stats = MaintenanceService.get_maintenance_statistics(start_date, end_date)
    
    return render_template('reports/maintenance.html',
        stats=stats,
        start_date=start_date,
        end_date=end_date
    )


@reports_bp.route('/predictions')
@login_required
def predictions():
    """Прогноз ТО"""
    predictions = VehicleService.predict_maintenance_dates()
    
    return render_template('reports/predictions.html', predictions=predictions)


@reports_bp.route('/export/vehicles')
@login_required
def export_vehicles():
    """Экспорт списка ТС в Excel"""
    output = ReportService.export_vehicles_to_excel()
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.EXPORT,
        entity_type='vehicle',
        description='Экспорт списка ТС в Excel',
        request=request
    )
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'autopark_{date.today().isoformat()}.xlsx'
    )


@reports_bp.route('/export/maintenance')
@login_required
def export_maintenance():
    """Экспорт истории ТО в Excel"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = date.fromisoformat(start_date)
    if end_date:
        end_date = date.fromisoformat(end_date)
    
    output = ReportService.export_maintenance_to_excel(start_date, end_date)
    
    AuditLog.log(
        user=current_user,
        action=AuditAction.EXPORT,
        entity_type='maintenance',
        description='Экспорт истории ТО в Excel',
        request=request
    )
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'maintenance_{date.today().isoformat()}.xlsx'
    )


@reports_bp.route('/audit')
@login_required
def audit():
    """Журнал аудита"""
    if not current_user.is_admin():
        flash('Доступ запрещён', 'danger')
        return redirect(url_for('main.dashboard'))
    
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    # Фильтры
    user_id = request.args.get('user_id', type=int)
    entity_type = request.args.get('entity_type')
    action = request.args.get('action')
    
    query = AuditLog.query
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if action:
        from app.models.audit import AuditAction
        query = query.filter(AuditLog.action == AuditAction(action))
    
    pagination = query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Получаем всех пользователей для фильтра
    from app.models.user import User
    users = User.query.order_by(User.last_name).all()
    
    return render_template('reports/audit.html',
        logs=pagination.items,
        pagination=pagination,
        users=users,
        selected_user_id=user_id,
        selected_entity_type=entity_type,
        selected_action=action
    )


from flask import redirect
