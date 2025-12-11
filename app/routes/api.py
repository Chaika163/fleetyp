"""
API маршруты
"""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user

from app.models.vehicle import Vehicle
from app.models.maintenance import Maintenance, MaintenanceStatus
from app.models.notification import Notification
from app.services.vehicle_service import VehicleService
from app.services.notification_service import NotificationService

api_bp = Blueprint('api', __name__)


@api_bp.route('/vehicles')
@login_required
def get_vehicles():
    """Получение списка ТС"""
    vehicles = Vehicle.query.order_by(Vehicle.registration_number).all()
    return jsonify([v.to_dict() for v in vehicles])


@api_bp.route('/vehicles/<int:id>')
@login_required
def get_vehicle(id):
    """Получение ТС по ID"""
    vehicle = Vehicle.query.get_or_404(id)
    return jsonify(vehicle.to_dict())


@api_bp.route('/vehicles/<int:id>/maintenance-prediction')
@login_required
def get_maintenance_prediction(id):
    """Прогноз ТО для ТС"""
    vehicle = Vehicle.query.get_or_404(id)
    
    return jsonify({
        'vehicle_id': vehicle.id,
        'current_mileage': vehicle.current_mileage,
        'km_until_maintenance': vehicle.km_until_next_maintenance,
        'days_until_maintenance': vehicle.days_until_next_maintenance,
        'predicted_date': vehicle.predict_next_maintenance_date().isoformat() if vehicle.predict_next_maintenance_date() else None,
        'needs_maintenance': vehicle.needs_maintenance,
        'maintenance_warning': vehicle.maintenance_warning
    })


@api_bp.route('/maintenance/upcoming')
@login_required
def get_upcoming_maintenance():
    """Предстоящее ТО"""
    days = request.args.get('days', 30, type=int)
    from app.services.maintenance_service import MaintenanceService
    
    records = MaintenanceService.get_upcoming_maintenance(days)
    return jsonify([m.to_dict() for m in records])


@api_bp.route('/maintenance/overdue')
@login_required
def get_overdue_maintenance():
    """Просроченное ТО"""
    from app.services.maintenance_service import MaintenanceService
    
    records = MaintenanceService.get_overdue_maintenance()
    return jsonify([m.to_dict() for m in records])


@api_bp.route('/statistics/fleet')
@login_required
def get_fleet_statistics():
    """Статистика автопарка"""
    stats = VehicleService.get_fleet_statistics()
    return jsonify(stats)


@api_bp.route('/notifications')
@login_required
def get_notifications():
    """Уведомления пользователя"""
    limit = request.args.get('limit', 20, type=int)
    unread_only = request.args.get('unread', 'false').lower() == 'true'
    
    notifications = NotificationService.get_user_notifications(
        current_user.id, unread_only=unread_only, limit=limit
    )
    
    return jsonify({
        'notifications': [n.to_dict() for n in notifications],
        'unread_count': NotificationService.get_unread_count(current_user.id)
    })


@api_bp.route('/notifications/<int:id>/read', methods=['POST'])
@login_required
def mark_notification_read(id):
    """Отметить уведомление прочитанным"""
    success = NotificationService.mark_as_read(id, current_user.id)
    return jsonify({'success': success})
