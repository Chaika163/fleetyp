"""
Сервис транспортных средств
"""
from datetime import date, timedelta
from decimal import Decimal

from app import db
from app.models.vehicle import Vehicle, VehicleStatus, VehicleType, FuelType
from app.models.mileage import MileageRecord
from app.models.audit import AuditLog, AuditAction


class VehicleService:
    """Сервис для работы с транспортными средствами"""
    
    @staticmethod
    def get_all_active():
        """Получение всех активных ТС"""
        return Vehicle.query.filter(
            Vehicle.status != VehicleStatus.DECOMMISSIONED
        ).order_by(Vehicle.registration_number).all()
    
    @staticmethod
    def get_by_id(vehicle_id):
        """Получение ТС по ID"""
        return Vehicle.query.get(vehicle_id)
    
    @staticmethod
    def get_by_registration(registration_number):
        """Получение ТС по госномеру"""
        return Vehicle.query.filter_by(
            registration_number=registration_number.upper()
        ).first()
    
    @staticmethod
    def create_vehicle(data, user=None, request=None):
        """Создание нового ТС"""
        vehicle = Vehicle(
            registration_number=data['registration_number'].upper(),
            vin=data['vin'].upper(),
            brand=data['brand'],
            model=data['model'],
            year=data['year'],
            color=data.get('color'),
            vehicle_type=VehicleType(data['vehicle_type']),
            fuel_type=FuelType(data['fuel_type']),
            status=VehicleStatus(data.get('status', 'active')),
            engine_volume=data.get('engine_volume'),
            engine_power=data.get('engine_power'),
            fuel_consumption=data.get('fuel_consumption'),
            current_mileage=data.get('current_mileage', 0),
            initial_mileage=data.get('initial_mileage', 0),
            insurance_number=data.get('insurance_number'),
            insurance_expires=data.get('insurance_expires'),
            tech_inspection_expires=data.get('tech_inspection_expires'),
            last_maintenance_date=data.get('last_maintenance_date'),
            last_maintenance_mileage=data.get('last_maintenance_mileage', 0),
            maintenance_interval_km=data.get('maintenance_interval_km', 10000),
            maintenance_interval_months=data.get('maintenance_interval_months', 6),
            purchase_date=data.get('purchase_date'),
            purchase_price=data.get('purchase_price'),
            responsible_user_id=data.get('responsible_user_id'),
            department_id=data.get('department_id'),
            notes=data.get('notes')
        )
        
        db.session.add(vehicle)
        db.session.commit()
        
        # Аудит
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.CREATE,
                entity_type='vehicle',
                entity_id=vehicle.id,
                entity_name=vehicle.display_name,
                description=f'Создано ТС: {vehicle.display_name}',
                new_values={'registration_number': vehicle.registration_number, 'vin': vehicle.vin},
                request=request
            )
        
        return vehicle
    
    @staticmethod
    def update_vehicle(vehicle, data, user=None, request=None):
        """Обновление ТС"""
        old_values = {
            'registration_number': vehicle.registration_number,
            'current_mileage': vehicle.current_mileage,
            'status': vehicle.status.value
        }
        
        # Обновление полей
        if 'registration_number' in data:
            vehicle.registration_number = data['registration_number'].upper()
        if 'vin' in data:
            vehicle.vin = data['vin'].upper()
        if 'brand' in data:
            vehicle.brand = data['brand']
        if 'model' in data:
            vehicle.model = data['model']
        if 'year' in data:
            vehicle.year = data['year']
        if 'color' in data:
            vehicle.color = data['color']
        if 'vehicle_type' in data:
            vehicle.vehicle_type = VehicleType(data['vehicle_type'])
        if 'fuel_type' in data:
            vehicle.fuel_type = FuelType(data['fuel_type'])
        if 'status' in data:
            vehicle.status = VehicleStatus(data['status'])
        if 'engine_volume' in data:
            vehicle.engine_volume = data['engine_volume']
        if 'engine_power' in data:
            vehicle.engine_power = data['engine_power']
        if 'fuel_consumption' in data:
            vehicle.fuel_consumption = data['fuel_consumption']
        if 'current_mileage' in data:
            vehicle.current_mileage = data['current_mileage']
        if 'insurance_number' in data:
            vehicle.insurance_number = data['insurance_number']
        if 'insurance_expires' in data:
            vehicle.insurance_expires = data['insurance_expires']
        if 'tech_inspection_expires' in data:
            vehicle.tech_inspection_expires = data['tech_inspection_expires']
        if 'last_maintenance_date' in data:
            vehicle.last_maintenance_date = data['last_maintenance_date']
        if 'last_maintenance_mileage' in data:
            vehicle.last_maintenance_mileage = data['last_maintenance_mileage']
        if 'maintenance_interval_km' in data:
            vehicle.maintenance_interval_km = data['maintenance_interval_km']
        if 'maintenance_interval_months' in data:
            vehicle.maintenance_interval_months = data['maintenance_interval_months']
        if 'purchase_date' in data:
            vehicle.purchase_date = data['purchase_date']
        if 'purchase_price' in data:
            vehicle.purchase_price = data['purchase_price']
        if 'responsible_user_id' in data:
            vehicle.responsible_user_id = data['responsible_user_id']
        if 'department_id' in data:
            vehicle.department_id = data['department_id']
        if 'notes' in data:
            vehicle.notes = data['notes']
        
        db.session.commit()
        
        # Аудит
        if user:
            new_values = {
                'registration_number': vehicle.registration_number,
                'current_mileage': vehicle.current_mileage,
                'status': vehicle.status.value
            }
            AuditLog.log(
                user=user,
                action=AuditAction.UPDATE,
                entity_type='vehicle',
                entity_id=vehicle.id,
                entity_name=vehicle.display_name,
                description=f'Обновлено ТС: {vehicle.display_name}',
                old_values=old_values,
                new_values=new_values,
                request=request
            )
        
        return vehicle
    
    @staticmethod
    def delete_vehicle(vehicle, user=None, request=None):
        """Удаление ТС (списание)"""
        vehicle_name = vehicle.display_name
        
        # Аудит до удаления
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.DELETE,
                entity_type='vehicle',
                entity_id=vehicle.id,
                entity_name=vehicle_name,
                description=f'Удалено ТС: {vehicle_name}',
                request=request
            )
        
        db.session.delete(vehicle)
        db.session.commit()
        
        return True
    
    @staticmethod
    def decommission_vehicle(vehicle, user=None, request=None):
        """Списание ТС"""
        old_status = vehicle.status.value
        vehicle.status = VehicleStatus.DECOMMISSIONED
        db.session.commit()
        
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.UPDATE,
                entity_type='vehicle',
                entity_id=vehicle.id,
                entity_name=vehicle.display_name,
                description=f'ТС списано: {vehicle.display_name}',
                old_values={'status': old_status},
                new_values={'status': 'decommissioned'},
                request=request
            )
        
        return vehicle
    
    @staticmethod
    def record_mileage(vehicle, record_date, mileage, fuel_consumed=None, 
                      fuel_cost=None, driver_name=None, route_description=None,
                      notes=None, user=None, request=None):
        """Запись пробега"""
        record = MileageRecord(
            vehicle_id=vehicle.id,
            record_date=record_date,
            mileage=mileage,
            fuel_consumed=fuel_consumed,
            fuel_cost=fuel_cost,
            driver_name=driver_name,
            route_description=route_description,
            notes=notes,
            created_by_id=user.id if user else None
        )
        
        db.session.add(record)
        
        # Обновляем текущий пробег ТС
        if mileage > vehicle.current_mileage:
            vehicle.current_mileage = mileage
        
        db.session.commit()
        
        if user:
            AuditLog.log(
                user=user,
                action=AuditAction.CREATE,
                entity_type='mileage',
                entity_id=record.id,
                entity_name=f'{vehicle.registration_number} - {record_date}',
                description=f'Записан пробег {mileage:,} км для {vehicle.display_name}',
                request=request
            )
        
        return record
    
    @staticmethod
    def get_fleet_statistics():
        all_vehicles = Vehicle.query.all()
        active = [v for v in all_vehicles if v.status == VehicleStatus.ACTIVE]
        in_maintenance = [v for v in all_vehicles if v.status == VehicleStatus.IN_MAINTENANCE]
        decommissioned = [v for v in all_vehicles if v.status == VehicleStatus.DECOMMISSIONED]
        
        needs_maintenance = [v for v in active if v.needs_maintenance]
        maintenance_warning = [v for v in active if v.maintenance_warning and not v.needs_maintenance]
        
        by_type = {}
        for v in all_vehicles:
            type_name = v.vehicle_type.get_display_name()
            by_type[type_name] = by_type.get(type_name, 0) + 1
        
        by_fuel = {}
        for v in all_vehicles:
            fuel_name = v.fuel_type.get_display_name()
            by_fuel[fuel_name] = by_fuel.get(fuel_name, 0) + 1
        
        total_mileage = sum(v.current_mileage for v in all_vehicles)
        
        today = date.today()
        soon = today + timedelta(days=30)
        
        insurance_expiring = [v for v in active if v.insurance_expires and today < v.insurance_expires <= soon]
        insurance_expired = [v for v in active if v.insurance_expires and v.insurance_expires <= today]
        inspection_expiring = [v for v in active if v.tech_inspection_expires and today < v.tech_inspection_expires <= soon]
        inspection_expired = [v for v in active if v.tech_inspection_expires and v.tech_inspection_expires <= today]
        
        return {
            'total': len(all_vehicles),
            'active': len(active),
            'in_maintenance': len(in_maintenance),
            'decommissioned': len(decommissioned),
            'needs_maintenance': len(needs_maintenance),
            'maintenance_warning': len(maintenance_warning),
            'by_type': by_type,
            'by_fuel': by_fuel,
            'total_mileage': total_mileage,
            'insurance_expiring': len(insurance_expiring),
            'insurance_expired': len(insurance_expired),
            'inspection_expiring': len(inspection_expiring),
            'inspection_expired': len(inspection_expired)
        }
    
    @staticmethod
    def predict_maintenance_dates():
        """Прогноз дат ТО для всех активных ТС"""
        vehicles = Vehicle.query.filter(
            Vehicle.status == VehicleStatus.ACTIVE
        ).all()
        
        predictions = []
        for vehicle in vehicles:
            predicted_date = vehicle.predict_next_maintenance_date()
            predictions.append({
                'vehicle': vehicle,
                'predicted_date': predicted_date,
                'km_until': vehicle.km_until_next_maintenance,
                'days_until': vehicle.days_until_next_maintenance
            })
        
        # Сортировка по ближайшей дате
        predictions.sort(key=lambda x: x['predicted_date'] or date.max)
        
        return predictions
