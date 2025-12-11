"""
Точка входа приложения
"""
import os
from app import create_app, db
from app.models import User, Vehicle, Maintenance, MileageRecord, Notification, AuditLog
from app.models.user import UserRole

app = create_app(os.environ.get('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    """Контекст для flask shell"""
    return {
        'db': db,
        'User': User,
        'Vehicle': Vehicle,
        'Maintenance': Maintenance,
        'MileageRecord': MileageRecord,
        'Notification': Notification,
        'AuditLog': AuditLog
    }


@app.cli.command('init-db')
def init_db():
    """Инициализация базы данных"""
    db.create_all()
    print('База данных создана.')


@app.cli.command('create-admin')
def create_admin():
    """Создание администратора по умолчанию"""
    if User.query.filter_by(username='admin').first():
        print('Администратор уже существует.')
        return
    
    admin = User(
        username='admin',
        email='admin@fleetmanagement.ru',
        first_name='Администратор',
        last_name='Системы',
        role=UserRole.ADMIN,
        is_active=True
    )
    admin.set_password('admin123')
    
    db.session.add(admin)
    db.session.commit()
    
    print('Администратор создан:')
    print('  Логин: admin')
    print('  Пароль: admin123')


@app.cli.command('seed-demo')
def seed_demo():
    """Заполнение демо-данными"""
    from datetime import date, timedelta
    from app.models.vehicle import VehicleType, FuelType, VehicleStatus
    from app.models.maintenance import MaintenanceType, MaintenanceStatus
    
    # Создаём пользователей
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@fleet.ru',
            first_name='Администратор',
            last_name='Системы',
            role=UserRole.ADMIN
        )
        admin.set_password('admin123')
        db.session.add(admin)
    
    if not User.query.filter_by(username='manager').first():
        manager = User(
            username='manager',
            email='manager@fleet.ru',
            first_name='Иван',
            last_name='Петров',
            patronymic='Сергеевич',
            role=UserRole.MANAGER
        )
        manager.set_password('manager123')
        db.session.add(manager)
    
    if not User.query.filter_by(username='operator').first():
        operator = User(
            username='operator',
            email='operator@fleet.ru',
            first_name='Мария',
            last_name='Сидорова',
            role=UserRole.OPERATOR
        )
        operator.set_password('operator123')
        db.session.add(operator)
    
    db.session.commit()
    
    # Создаём транспортные средства
    vehicles_data = [
        {
            'registration_number': 'А123БВ77',
            'vin': 'XTA21703080000001',
            'brand': 'LADA',
            'model': 'Vesta',
            'year': 2022,
            'color': 'Белый',
            'vehicle_type': VehicleType.CAR,
            'fuel_type': FuelType.PETROL_95,
            'current_mileage': 45000,
            'last_maintenance_date': date.today() - timedelta(days=60),
            'last_maintenance_mileage': 40000,
            'maintenance_interval_km': 10000,
            'responsible_person': 'Петров И.С.',
            'department': 'Отдел логистики'
        },
        {
            'registration_number': 'В456ГД78',
            'vin': 'WDB9634031L000002',
            'brand': 'Mercedes-Benz',
            'model': 'Sprinter',
            'year': 2021,
            'color': 'Серый',
            'vehicle_type': VehicleType.MINIBUS,
            'fuel_type': FuelType.DIESEL,
            'current_mileage': 120000,
            'last_maintenance_date': date.today() - timedelta(days=30),
            'last_maintenance_mileage': 115000,
            'maintenance_interval_km': 15000,
            'responsible_person': 'Козлов А.В.',
            'department': 'Транспортный отдел'
        },
        {
            'registration_number': 'Е789ЖЗ99',
            'vin': 'XTAKS045LE0000003',
            'brand': 'КАМАЗ',
            'model': '65115',
            'year': 2020,
            'color': 'Оранжевый',
            'vehicle_type': VehicleType.TRUCK,
            'fuel_type': FuelType.DIESEL,
            'current_mileage': 89500,
            'last_maintenance_date': date.today() - timedelta(days=120),
            'last_maintenance_mileage': 80000,
            'maintenance_interval_km': 10000,
            'responsible_person': 'Смирнов В.П.',
            'department': 'Грузоперевозки'
        },
        {
            'registration_number': 'К012ЛМ50',
            'vin': 'Z8NFEAC15ES000004',
            'brand': 'Hyundai',
            'model': 'Solaris',
            'year': 2023,
            'color': 'Синий',
            'vehicle_type': VehicleType.CAR,
            'fuel_type': FuelType.PETROL_92,
            'current_mileage': 15000,
            'last_maintenance_date': date.today() - timedelta(days=90),
            'last_maintenance_mileage': 10000,
            'maintenance_interval_km': 15000,
            'responsible_person': 'Новиков Д.А.',
            'department': 'Административный отдел'
        },
        {
            'registration_number': 'Н345ОП77',
            'vin': 'XW8ZZZ61ZKG000005',
            'brand': 'Volkswagen',
            'model': 'Polo',
            'year': 2021,
            'color': 'Чёрный',
            'vehicle_type': VehicleType.CAR,
            'fuel_type': FuelType.PETROL_95,
            'current_mileage': 67000,
            'last_maintenance_date': date.today() - timedelta(days=45),
            'last_maintenance_mileage': 60000,
            'maintenance_interval_km': 15000,
            'responsible_person': 'Федоров К.Н.',
            'department': 'Отдел продаж'
        }
    ]
    
    for vdata in vehicles_data:
        if not Vehicle.query.filter_by(registration_number=vdata['registration_number']).first():
            vehicle = Vehicle(**vdata)
            db.session.add(vehicle)
    
    db.session.commit()
    
    # Создаём записи ТО
    vehicles = Vehicle.query.all()
    for vehicle in vehicles:
        if not vehicle.maintenance_records.first():
            # Плановое ТО
            m = Maintenance(
                vehicle_id=vehicle.id,
                maintenance_type=MaintenanceType.SCHEDULED,
                status=MaintenanceStatus.PLANNED,
                scheduled_date=date.today() + timedelta(days=14),
                description='Плановое ТО: замена масла, фильтров, диагностика'
            )
            db.session.add(m)
    
    db.session.commit()
    
    print('Демо-данные загружены.')
    print('Учётные записи:')
    print('  admin / admin123 (Администратор)')
    print('  manager / manager123 (Менеджер)')
    print('  operator / operator123 (Оператор)')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
