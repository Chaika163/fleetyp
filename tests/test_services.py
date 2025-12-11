import unittest
from datetime import date, timedelta
from decimal import Decimal

from app import create_app, db
from app.models.user import User, UserRole
from app.models.vehicle import Vehicle, VehicleType, FuelType, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceType, MaintenanceStatus
from app.models.department import Department
from app.services.vehicle_service import VehicleService
from app.services.maintenance_service import MaintenanceService


class TestVehicleService(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        
        self.vehicle1 = Vehicle(
            registration_number='А001АА 77',
            vin='XWEGJ41EBN0000001',
            brand='LADA',
            model='Vesta',
            year=2023,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_95,
            status=VehicleStatus.ACTIVE,
            current_mileage=50000,
            last_maintenance_mileage=40000,
            maintenance_interval_km=10000
        )
        self.vehicle2 = Vehicle(
            registration_number='В002ВВ 77',
            vin='XWEGJ41EBN0000002',
            brand='KIA',
            model='Rio',
            year=2022,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_95,
            status=VehicleStatus.DECOMMISSIONED,
            current_mileage=120000
        )
        db.session.add_all([self.vehicle1, self.vehicle2])
        db.session.commit()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_get_all_active(self):
        active_vehicles = VehicleService.get_all_active()
        
        self.assertEqual(len(active_vehicles), 1)
        self.assertEqual(active_vehicles[0].registration_number, 'А001АА 77')
    
    def test_get_fleet_statistics(self):
        stats = VehicleService.get_fleet_statistics()
        
        self.assertEqual(stats['total'], 2)
        self.assertEqual(stats['active'], 1)
        self.assertEqual(stats['decommissioned'], 1)


class TestMaintenanceService(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        
        self.vehicle = Vehicle(
            registration_number='А001АА 77',
            vin='XWEGJ41EBN0000001',
            brand='LADA',
            model='Vesta',
            year=2023,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_95,
            status=VehicleStatus.ACTIVE,
            current_mileage=50000
        )
        db.session.add(self.vehicle)
        db.session.commit()
        
        self.maintenance = Maintenance(
            vehicle_id=self.vehicle.id,
            maintenance_type=MaintenanceType.SCHEDULED,
            status=MaintenanceStatus.PLANNED,
            scheduled_date=date.today() + timedelta(days=5),
            description='Тестовое ТО'
        )
        db.session.add(self.maintenance)
        db.session.commit()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_get_upcoming_maintenance(self):
        upcoming = MaintenanceService.get_upcoming_maintenance(days=14)
        
        self.assertEqual(len(upcoming), 1)
        self.assertEqual(upcoming[0].description, 'Тестовое ТО')
    
    def test_get_overdue_maintenance(self):
        overdue_maintenance = Maintenance(
            vehicle_id=self.vehicle.id,
            maintenance_type=MaintenanceType.REPAIR,
            status=MaintenanceStatus.PLANNED,
            scheduled_date=date.today() - timedelta(days=3),
            description='Просроченное ТО'
        )
        db.session.add(overdue_maintenance)
        db.session.commit()
        
        overdue = MaintenanceService.get_overdue_maintenance()
        
        self.assertEqual(len(overdue), 1)
        self.assertEqual(overdue[0].description, 'Просроченное ТО')


if __name__ == '__main__':
    unittest.main()
