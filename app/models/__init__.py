"""
Модели данных
"""
from app.models.user import User
from app.models.department import Department
from app.models.vehicle import Vehicle, VehicleType, FuelType, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceType, MaintenanceStatus
from app.models.mileage import MileageRecord
from app.models.notification import Notification, NotificationType
from app.models.audit import AuditLog

__all__ = [
    'User',
    'Department',
    'Vehicle', 'VehicleType', 'FuelType', 'VehicleStatus',
    'Maintenance', 'MaintenanceType', 'MaintenanceStatus',
    'MileageRecord',
    'Notification', 'NotificationType',
    'AuditLog'
]
