"""
Сервисы приложения
"""
from app.services.notification_service import NotificationService
from app.services.maintenance_service import MaintenanceService
from app.services.vehicle_service import VehicleService
from app.services.report_service import ReportService

__all__ = [
    'NotificationService',
    'MaintenanceService',
    'VehicleService',
    'ReportService'
]
