"""
Сервис планировщика задач
"""
from datetime import date, timedelta
from flask import current_app

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

scheduler = BackgroundScheduler()


def check_maintenance_notifications():
    from app import db, create_app
    from app.models.vehicle import Vehicle, VehicleStatus
    from app.services.notification_service import NotificationService
    
    app = create_app()
    with app.app_context():
        vehicles = Vehicle.query.filter(
            Vehicle.status == VehicleStatus.ACTIVE
        ).all()
        
        warning_km = app.config.get('MAINTENANCE_WARNING_KM', 500)
        warning_days = app.config.get('MAINTENANCE_WARNING_DAYS', 7)
        
        for vehicle in vehicles:
            if vehicle.needs_maintenance:
                NotificationService.notify_maintenance_due(vehicle)
            elif vehicle.maintenance_warning:
                km_left = vehicle.km_until_next_maintenance
                days_left = vehicle.days_until_next_maintenance
                NotificationService.notify_maintenance_soon(vehicle, km_left, days_left)
            
            # Проверка страховки
            if vehicle.insurance_expires:
                days_until = (vehicle.insurance_expires - date.today()).days
                if 0 < days_until <= 30:
                    NotificationService.notify_insurance_expiring(vehicle, days_until)
            
            # Проверка техосмотра
            if vehicle.tech_inspection_expires:
                days_until = (vehicle.tech_inspection_expires - date.today()).days
                if 0 < days_until <= 30:
                    NotificationService.notify_inspection_expiring(vehicle, days_until)


def cleanup_old_notifications():
    """Очистка старых уведомлений"""
    from app import create_app
    from app.services.notification_service import NotificationService
    
    app = create_app()
    with app.app_context():
        NotificationService.delete_old_notifications(days=30)


def init_scheduler(app):
    """Инициализация планировщика"""
    if not scheduler.running:
        # Проверка ТО каждые 6 часов
        scheduler.add_job(
            func=check_maintenance_notifications,
            trigger=IntervalTrigger(hours=6),
            id='check_maintenance',
            name='Проверка уведомлений о ТО',
            replace_existing=True
        )
        
        # Очистка уведомлений раз в сутки
        scheduler.add_job(
            func=cleanup_old_notifications,
            trigger=IntervalTrigger(hours=24),
            id='cleanup_notifications',
            name='Очистка старых уведомлений',
            replace_existing=True
        )
        
        scheduler.start()
        app.logger.info('Планировщик задач запущен')
