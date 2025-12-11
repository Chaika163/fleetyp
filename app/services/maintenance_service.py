"""
Сервис технического обслуживания
"""
from datetime import date, timedelta
from decimal import Decimal

from app import db
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceType, MaintenanceStatus
from app.models.audit import AuditLog, AuditAction


class MaintenanceService:
    """Сервис для работы с техническим обслуживанием"""
    
    @staticmethod
    def get_upcoming_maintenance(days=30):
        """Получение предстоящего ТО"""
        end_date = date.today() + timedelta(days=days)
        
        return Maintenance.query.filter(
            Maintenance.status.in_([MaintenanceStatus.PLANNED, MaintenanceStatus.IN_PROGRESS]),
            Maintenance.scheduled_date <= end_date
        ).order_by(Maintenance.scheduled_date.asc()).all()
    
    @staticmethod
    def get_overdue_maintenance():
        """Получение просроченного ТО"""
        return Maintenance.query.filter(
            Maintenance.status.in_([MaintenanceStatus.PLANNED]),
            Maintenance.scheduled_date < date.today()
        ).order_by(Maintenance.scheduled_date.asc()).all()
    
    @staticmethod
    def get_vehicles_needing_maintenance():
        """Получение ТС, требующих ТО"""
        vehicles = Vehicle.query.filter(
            Vehicle.status == VehicleStatus.ACTIVE
        ).all()
        
        return [v for v in vehicles if v.needs_maintenance]
    
    @staticmethod
    def get_vehicles_with_maintenance_warning():
        """Получение ТС с предупреждением о скором ТО"""
        vehicles = Vehicle.query.filter(
            Vehicle.status == VehicleStatus.ACTIVE
        ).all()
        
        return [v for v in vehicles if v.maintenance_warning and not v.needs_maintenance]
    
    @staticmethod
    def create_scheduled_maintenance(vehicle, scheduled_date, description, 
                                     service_center=None, user=None, request=None):
        maintenance = Maintenance(
            vehicle_id=vehicle.id,
            maintenance_type=MaintenanceType.SCHEDULED,
            status=MaintenanceStatus.PLANNED,
            scheduled_date=scheduled_date,
            description=description,
            service_center=service_center,
            created_by_id=user.id if user else None
        )
        
        db.session.add(maintenance)
        db.session.commit()
        
        # Аудит
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.CREATE,
                entity_type='maintenance',
                entity_id=maintenance.id,
                entity_name=f'{maintenance.maintenance_type.get_display_name()} - {vehicle.registration_number}',
                description=f'Создано плановое ТО для {vehicle.display_name}',
                request=request
            )
        
        return maintenance
    
    @staticmethod
    def complete_maintenance(maintenance, mileage, work_performed, 
                            parts_cost=0, labor_cost=0, 
                            completion_date=None, user=None, request=None):
        """Завершение ТО"""
        old_status = maintenance.status.value
        
        maintenance.status = MaintenanceStatus.COMPLETED
        maintenance.completion_date = completion_date or date.today()
        maintenance.mileage_at_service = mileage
        maintenance.work_performed = work_performed
        maintenance.parts_cost = Decimal(str(parts_cost))
        maintenance.labor_cost = Decimal(str(labor_cost))
        maintenance.calculate_total_cost()
        
        # Обновляем данные о ТО в транспортном средстве
        vehicle = maintenance.vehicle
        if vehicle:
            vehicle.last_maintenance_date = maintenance.completion_date
            vehicle.last_maintenance_mileage = mileage
            vehicle.current_mileage = max(vehicle.current_mileage, mileage)
            vehicle.status = VehicleStatus.ACTIVE
        
        db.session.commit()
        
        # Аудит
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.UPDATE,
                entity_type='maintenance',
                entity_id=maintenance.id,
                entity_name=f'{maintenance.maintenance_type.get_display_name()} - {vehicle.registration_number}',
                description=f'ТО завершено для {vehicle.display_name}',
                old_values={'status': old_status},
                new_values={'status': 'completed', 'total_cost': float(maintenance.total_cost)},
                request=request
            )
        
        return maintenance
    
    @staticmethod
    def cancel_maintenance(maintenance, reason=None, user=None, request=None):
        """Отмена ТО"""
        old_status = maintenance.status.value
        
        maintenance.status = MaintenanceStatus.CANCELLED
        if reason:
            maintenance.notes = f'{maintenance.notes or ""}\n\nПричина отмены: {reason}'.strip()
        
        if maintenance.vehicle:
            maintenance.vehicle.status = VehicleStatus.ACTIVE
        
        db.session.commit()
        
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.UPDATE,
                entity_type='maintenance',
                entity_id=maintenance.id,
                entity_name=f'{maintenance.maintenance_type.get_display_name()}',
                description=f'ТО отменено. Причина: {reason or "Не указана"}',
                old_values={'status': old_status},
                new_values={'status': 'cancelled'},
                request=request
            )
        
        return maintenance
    
    @staticmethod
    def start_maintenance(maintenance, user=None, request=None):
        """Начало ТО"""
        old_status = maintenance.status.value
        
        maintenance.status = MaintenanceStatus.IN_PROGRESS
        maintenance.start_date = date.today()
        
        if maintenance.vehicle:
            maintenance.vehicle.status = VehicleStatus.IN_MAINTENANCE
        
        db.session.commit()
        
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.UPDATE,
                entity_type='maintenance',
                entity_id=maintenance.id,
                entity_name=f'{maintenance.maintenance_type.get_display_name()}',
                description=f'ТО начато для {maintenance.vehicle.display_name}',
                old_values={'status': old_status},
                new_values={'status': 'in_progress'},
                request=request
            )
        
        return maintenance
    
    @staticmethod
    def get_maintenance_statistics(start_date=None, end_date=None):
        """Статистика по ТО"""
        query = Maintenance.query
        
        if start_date:
            query = query.filter(Maintenance.scheduled_date >= start_date)
        if end_date:
            query = query.filter(Maintenance.scheduled_date <= end_date)
        
        all_records = query.all()
        
        completed = [m for m in all_records if m.status == MaintenanceStatus.COMPLETED]
        
        total_cost = sum(m.total_cost or 0 for m in completed)
        parts_cost = sum(m.parts_cost or 0 for m in completed)
        labor_cost = sum(m.labor_cost or 0 for m in completed)
        
        by_type = {}
        for m in all_records:
            type_name = m.maintenance_type.get_display_name()
            if type_name not in by_type:
                by_type[type_name] = {'count': 0, 'cost': Decimal('0')}
            by_type[type_name]['count'] += 1
            if m.total_cost:
                by_type[type_name]['cost'] += m.total_cost
        
        return {
            'total': len(all_records),
            'completed': len(completed),
            'planned': len([m for m in all_records if m.status == MaintenanceStatus.PLANNED]),
            'in_progress': len([m for m in all_records if m.status == MaintenanceStatus.IN_PROGRESS]),
            'cancelled': len([m for m in all_records if m.status == MaintenanceStatus.CANCELLED]),
            'overdue': len([m for m in all_records if m.is_overdue]),
            'total_cost': float(total_cost),
            'parts_cost': float(parts_cost),
            'labor_cost': float(labor_cost),
            'by_type': by_type
        }
