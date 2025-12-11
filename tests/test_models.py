import unittest
from datetime import date, timedelta
from decimal import Decimal

from app import create_app, db
from app.models.user import User, UserRole
from app.models.vehicle import Vehicle, VehicleType, FuelType, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceType, MaintenanceStatus
from app.models.department import Department


class TestUserModel(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_user_creation(self):
        user = User(
            username='testuser',
            email='test@test.ru',
            first_name='Тест',
            last_name='Тестов',
            role=UserRole.OPERATOR
        )
        user.set_password('TestPass123!')
        db.session.add(user)
        db.session.commit()
        
        self.assertIsNotNone(user.id)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@test.ru')
    
    def test_password_hashing(self):
        user = User(username='testuser', email='test@test.ru', 
                    first_name='Тест', last_name='Тестов')
        user.set_password('SecurePass123!')
        
        self.assertFalse(user.check_password('WrongPassword'))
        self.assertTrue(user.check_password('SecurePass123!'))
    
    def test_user_roles(self):
        admin = User(username='admin', email='admin@test.ru',
                     first_name='Админ', last_name='Админов', role=UserRole.ADMIN)
        manager = User(username='manager', email='manager@test.ru',
                       first_name='Менеджер', last_name='Менеджеров', role=UserRole.MANAGER)
        operator = User(username='operator', email='operator@test.ru',
                        first_name='Оператор', last_name='Операторов', role=UserRole.OPERATOR)
        
        self.assertTrue(admin.is_admin())
        self.assertFalse(manager.is_admin())
        self.assertTrue(manager.can_edit())
        self.assertFalse(operator.can_edit())
    
    def test_full_name(self):
        user = User(first_name='Иван', last_name='Иванов', patronymic='Иванович',
                    username='ivanov', email='ivanov@test.ru')
        
        self.assertEqual(user.full_name, 'Иванов Иван Иванович')
        self.assertIn('Иванов', user.short_name)


class TestVehicleModel(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_vehicle_creation(self):
        vehicle = Vehicle(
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
        db.session.add(vehicle)
        db.session.commit()
        
        self.assertIsNotNone(vehicle.id)
        self.assertEqual(vehicle.brand, 'LADA')
        self.assertIn('LADA Vesta', vehicle.display_name)
    
    def test_km_until_maintenance(self):
        vehicle = Vehicle(
            registration_number='А002АА 77',
            vin='XWEGJ41EBN0000002',
            brand='KIA',
            model='Rio',
            year=2022,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_95,
            status=VehicleStatus.ACTIVE,
            current_mileage=45000,
            last_maintenance_mileage=40000,
            maintenance_interval_km=10000
        )
        
        self.assertEqual(vehicle.km_until_next_maintenance, 5000)
    
    def test_needs_maintenance(self):
        vehicle = Vehicle(
            registration_number='А003АА 77',
            vin='XWEGJ41EBN0000003',
            brand='Hyundai',
            model='Solaris',
            year=2021,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_92,
            status=VehicleStatus.ACTIVE,
            current_mileage=50500,
            last_maintenance_mileage=40000,
            maintenance_interval_km=10000
        )
        
        self.assertTrue(vehicle.needs_maintenance)
    
    def test_maintenance_warning(self):
        vehicle = Vehicle(
            registration_number='А004АА 77',
            vin='XWEGJ41EBN0000004',
            brand='Geely',
            model='Coolray',
            year=2024,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_95,
            status=VehicleStatus.ACTIVE,
            current_mileage=49500,
            last_maintenance_mileage=40000,
            maintenance_interval_km=10000
        )
        
        self.assertTrue(vehicle.maintenance_warning)
        self.assertFalse(vehicle.needs_maintenance)


class TestMaintenanceModel(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        
        self.vehicle = Vehicle(
            registration_number='А005АА 77',
            vin='XWEGJ41EBN0000005',
            brand='Haval',
            model='Jolion',
            year=2024,
            vehicle_type=VehicleType.CAR,
            fuel_type=FuelType.PETROL_92,
            status=VehicleStatus.ACTIVE,
            current_mileage=30000
        )
        db.session.add(self.vehicle)
        db.session.commit()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_maintenance_creation(self):
        maintenance = Maintenance(
            vehicle_id=self.vehicle.id,
            maintenance_type=MaintenanceType.SCHEDULED,
            status=MaintenanceStatus.PLANNED,
            scheduled_date=date.today() + timedelta(days=7),
            description='Плановое ТО'
        )
        db.session.add(maintenance)
        db.session.commit()
        
        self.assertIsNotNone(maintenance.id)
        self.assertEqual(maintenance.maintenance_type, MaintenanceType.SCHEDULED)
    
    def test_maintenance_overdue(self):
        maintenance = Maintenance(
            vehicle_id=self.vehicle.id,
            maintenance_type=MaintenanceType.SCHEDULED,
            status=MaintenanceStatus.PLANNED,
            scheduled_date=date.today() - timedelta(days=5),
            description='Просроченное ТО'
        )
        db.session.add(maintenance)
        db.session.commit()
        
        self.assertTrue(maintenance.is_overdue)
    
    def test_maintenance_total_cost(self):
        maintenance = Maintenance(
            vehicle_id=self.vehicle.id,
            maintenance_type=MaintenanceType.REPAIR,
            status=MaintenanceStatus.COMPLETED,
            scheduled_date=date.today(),
            description='Ремонт',
            parts_cost=Decimal('5000.00'),
            labor_cost=Decimal('3000.00')
        )
        maintenance.total_cost = maintenance.parts_cost + maintenance.labor_cost
        db.session.add(maintenance)
        db.session.commit()
        
        self.assertEqual(maintenance.total_cost, Decimal('8000.00'))


class TestDepartmentModel(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_department_creation(self):
        dept = Department(
            name='Отдел логистики',
            description='Управление логистикой'
        )
        db.session.add(dept)
        db.session.commit()
        
        self.assertIsNotNone(dept.id)
        self.assertEqual(dept.name, 'Отдел логистики')


if __name__ == '__main__':
    unittest.main()
