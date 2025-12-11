"""
Скрипт заполнения базы данных реальными тестовыми данными
"""
import random
from datetime import date, datetime, timedelta
from decimal import Decimal

from app import create_app, db
from app.models import (
    User, Department, Vehicle, Maintenance, MileageRecord, Notification,
    VehicleType, FuelType, VehicleStatus, MaintenanceType, MaintenanceStatus,
    NotificationType
)
from app.models.user import UserRole

# Цены на топливо
FUEL_PRICES = {
    'petrol_92': Decimal('62.10'),
    'petrol_95': Decimal('67.80'),
    'petrol_98': Decimal('75.50'),
    'diesel': Decimal('72.36'),
    'gas': Decimal('32.00'),
}

# Расценки на ТО по классам авто (запчасти_мин, запчасти_макс, работа_мин, работа_макс)
MAINTENANCE_COSTS = {
    'budget': (3000, 8000, 2000, 5000),      # LADA, Geely
    'standard': (5000, 15000, 3000, 8000),   # KIA, Hyundai, Haval
    'premium': (15000, 40000, 8000, 20000),  # BMW, Mercedes, Audi
}

# Классификация марок
BRAND_CLASS = {
    'LADA': 'budget', 'Geely': 'budget',
    'KIA': 'standard', 'Hyundai': 'standard', 'Haval': 'standard', 'Chery': 'standard',
    'Skoda': 'standard', 'Volkswagen': 'standard',
    'BMW': 'premium', 'Mercedes-Benz': 'premium', 'Audi': 'premium', 'Lexus': 'premium',
}

# Сервисные центры
SERVICE_CENTERS = [
    'АвтоСервис «Мастер»',
    'СТО «Автолюкс»',
    'Техцентр «Профи»',
    'Автомастерская «Гараж»',
    'Сервис «Колесо»',
]

MECHANICS = [
    'Иванов С.А.', 'Петров В.И.', 'Сидоров А.П.', 
    'Козлов Д.М.', 'Николаев Е.В.', 'Федоров К.Н.'
]


def get_maintenance_cost(brand):
    """Получить стоимость ТО в зависимости от марки"""
    brand_class = BRAND_CLASS.get(brand, 'standard')
    costs = MAINTENANCE_COSTS[brand_class]
    parts = random.randint(costs[0], costs[1])
    labor = random.randint(costs[2], costs[3])
    return parts, labor


def create_users():
    """Создание пользователей"""
    users_data = [
        ('chayka_a', 'chayka@mail.ru', 'Алина', 'Чайка', None, UserRole.ADMIN),
        ('kondrashev_a', 'kondrashev@mail.ru', 'Алексей', 'Кондрашев', 'Владимирович', UserRole.MANAGER),
        ('pyanov_d', 'pyanov@mail.ru', 'Денис', 'Пьянов', 'Сергеевич', UserRole.MANAGER),
        ('oleynik_a', 'oleynik@mail.ru', 'Александр', 'Олейник', 'Игоревич', UserRole.OPERATOR),
        ('shilin_i', 'shilin@mail.ru', 'Игорь', 'Шилин', 'Петрович', UserRole.OPERATOR),
        ('yakushin_d', 'yakushin@mail.ru', 'Даниил', 'Якушин', 'Александрович', UserRole.OPERATOR),
    ]
    
    users = []
    for username, email, first_name, last_name, patronymic, role in users_data:
        user = User.query.filter_by(username=username).first()
        if not user:
            user = User(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                patronymic=patronymic,
                role=role,
                is_active=True
            )
            user.set_password('123456')
            db.session.add(user)
        users.append(user)
    
    db.session.commit()
    print(f'Создано пользователей: {len(users)}')
    return users


def create_departments(users):
    """Создание подразделений"""
    departments_data = [
        ('Транспортный отдел', 'ТО', 'Управление транспортом предприятия'),
        ('Отдел логистики', 'ОЛ', 'Логистика и доставка'),
        ('Административный отдел', 'АО', 'Административные нужды'),
        ('Отдел продаж', 'ОП', 'Работа с клиентами'),
        ('Служба безопасности', 'СБ', 'Охрана и безопасность'),
    ]
    
    departments = []
    for name, code, description in departments_data:
        dept = Department.query.filter_by(code=code).first()
        if not dept:
            dept = Department(
                name=name,
                code=code,
                description=description,
                head_id=random.choice(users[:3]).id if users else None
            )
            db.session.add(dept)
        departments.append(dept)
    
    db.session.commit()
    print(f'Создано подразделений: {len(departments)}')
    return departments


def create_vehicles(users, departments):
    """Создание транспортных средств"""
    vehicles_data = [
        # (госномер, VIN, марка, модель, год, цвет, тип, топливо, объём, мощность, расход, пробег)
        ('А123ВС77', 'XTA21703080000001', 'LADA', 'Vesta', 2022, 'Белый', VehicleType.CAR, FuelType.PETROL_92, 1.6, 106, 7.5, 45000),
        ('В456ГД78', 'XWEGU411BD0000002', 'Geely', 'Coolray', 2023, 'Серый', VehicleType.CAR, FuelType.PETROL_95, 1.5, 150, 8.2, 28000),
        ('Е789ЖК99', 'XWEPH81ABD0000003', 'Haval', 'Jolion', 2022, 'Чёрный', VehicleType.CAR, FuelType.PETROL_92, 1.5, 143, 8.8, 52000),
        ('К012МН50', 'XWEFB81CBD0000004', 'KIA', 'Rio', 2021, 'Красный', VehicleType.CAR, FuelType.PETROL_92, 1.6, 123, 6.9, 67000),
        ('Н345ОП77', 'WBAPH5C50BA000005', 'BMW', '320i', 2022, 'Синий', VehicleType.CAR, FuelType.PETROL_95, 2.0, 184, 7.1, 38000),
        ('Р678СТ78', 'WDD2050041A000006', 'Mercedes-Benz', 'C200', 2021, 'Белый', VehicleType.CAR, FuelType.PETROL_95, 1.5, 204, 6.8, 55000),
        ('У901ФХ99', 'WAUZZZ4G0JN000007', 'Audi', 'A4', 2023, 'Серебристый', VehicleType.CAR, FuelType.PETROL_95, 2.0, 190, 7.3, 22000),
        ('Ц234ЧШ50', 'XWEHM812JE0000008', 'Hyundai', 'Solaris', 2020, 'Жёлтый', VehicleType.CAR, FuelType.PETROL_92, 1.6, 123, 6.5, 89000),
        ('Щ567ЭЮ77', 'XTA217030K0000009', 'LADA', 'Granta', 2021, 'Серый', VehicleType.CAR, FuelType.PETROL_92, 1.6, 87, 7.0, 72000),
        ('Я890АБ78', 'TMBJB9NE1J0000010', 'Skoda', 'Octavia', 2022, 'Зелёный', VehicleType.CAR, FuelType.DIESEL, 2.0, 150, 5.2, 48000),
        ('А111АА77', 'XWEPH81ABC0000011', 'Haval', 'F7', 2023, 'Белый', VehicleType.CAR, FuelType.PETROL_92, 2.0, 190, 9.5, 18000),
        ('В222ВВ78', 'XWEGN411BD0000012', 'Geely', 'Atlas Pro', 2022, 'Чёрный', VehicleType.CAR, FuelType.PETROL_95, 1.5, 177, 8.9, 35000),
        ('С333СС99', 'XUFJA696JE0000013', 'Chery', 'Tiggo 7 Pro', 2023, 'Красный', VehicleType.CAR, FuelType.PETROL_92, 1.5, 147, 8.4, 15000),
        ('Т444ТТ50', 'WVWZZZ3CZWE000014', 'Volkswagen', 'Polo', 2021, 'Белый', VehicleType.CAR, FuelType.PETROL_95, 1.6, 110, 6.7, 58000),
        ('Х555ХХ77', 'JTJBK1BA5D2000015', 'Lexus', 'NX250', 2022, 'Чёрный', VehicleType.CAR, FuelType.PETROL_95, 2.5, 203, 8.5, 32000),
    ]
    
    vehicles = []
    for data in vehicles_data:
        reg_num = data[0]
        vehicle = Vehicle.query.filter_by(registration_number=reg_num).first()
        if not vehicle:
            # Рандомные даты в прошлом
            purchase_date = date.today() - timedelta(days=random.randint(180, 900))
            last_maintenance = date.today() - timedelta(days=random.randint(30, 120))
            insurance_exp = date.today() + timedelta(days=random.randint(30, 300))
            tech_exp = date.today() + timedelta(days=random.randint(60, 365))
            
            vehicle = Vehicle(
                registration_number=data[0],
                vin=data[1],
                brand=data[2],
                model=data[3],
                year=data[4],
                color=data[5],
                vehicle_type=data[6],
                fuel_type=data[7],
                engine_volume=data[8],
                engine_power=data[9],
                fuel_consumption=data[10],
                current_mileage=data[11],
                initial_mileage=data[11] - random.randint(5000, 20000),
                last_maintenance_date=last_maintenance,
                last_maintenance_mileage=data[11] - random.randint(3000, 8000),
                maintenance_interval_km=10000 if data[2] in ['LADA', 'Geely', 'Chery'] else 15000,
                purchase_date=purchase_date,
                purchase_price=Decimal(random.randint(800000, 5000000)),
                insurance_number=f'ХХХ{random.randint(1000000000, 9999999999)}',
                insurance_expires=insurance_exp,
                tech_inspection_expires=tech_exp,
                responsible_user_id=random.choice(users).id if users else None,
                department_id=random.choice(departments).id if departments else None,
                notes=f'Закреплён за подразделением'
            )
            db.session.add(vehicle)
        vehicles.append(vehicle)
    
    db.session.commit()
    print(f'Создано транспортных средств: {len(vehicles)}')
    return vehicles


def create_mileage_records(vehicles, users):
    """Создание записей пробега за последние 3 месяца"""
    records_count = 0
    
    for vehicle in vehicles:
        fuel_price = FUEL_PRICES.get(vehicle.fuel_type.value, Decimal('65.00'))
        consumption = vehicle.fuel_consumption or 8.0
        
        # Генерируем записи за последние 90 дней
        current_km = vehicle.initial_mileage
        for days_ago in range(90, 0, -1):
            if random.random() < 0.7:  # 70% дней с записями
                record_date = date.today() - timedelta(days=days_ago)
                daily_km = random.randint(50, 300)
                current_km += daily_km
                
                # Заправка примерно каждые 3-4 дня
                fuel = None
                fuel_cost = None
                if random.random() < 0.3:
                    fuel = round(random.uniform(20, 50), 1)
                    fuel_cost = fuel_price * Decimal(str(fuel))
                
                existing = MileageRecord.query.filter_by(
                    vehicle_id=vehicle.id, record_date=record_date
                ).first()
                
                if not existing:
                    record = MileageRecord(
                        vehicle_id=vehicle.id,
                        record_date=record_date,
                        mileage=current_km,
                        fuel_consumed=fuel,
                        fuel_cost=fuel_cost,
                        driver_name=random.choice([u.full_name for u in users]) if users else None,
                        route_description=random.choice([
                            'Офис - склад - офис',
                            'Развоз по городу',
                            'Командировка область',
                            'Клиентские визиты',
                            'Доставка документов',
                        ]),
                        created_by_id=random.choice(users).id if users else None
                    )
                    db.session.add(record)
                    records_count += 1
        
        # Обновляем текущий пробег
        vehicle.current_mileage = current_km
    
    db.session.commit()
    print(f'Создано записей пробега: {records_count}')


def create_maintenance_records(vehicles, users):
    """Создание записей ТО за последние 6 месяцев"""
    records_count = 0
    
    for vehicle in vehicles:
        parts_cost, labor_cost = get_maintenance_cost(vehicle.brand)
        
        # 2-4 записи ТО на машину
        for i in range(random.randint(2, 4)):
            days_ago = random.randint(30, 180)
            scheduled = date.today() - timedelta(days=days_ago)
            
            # Определяем статус
            if days_ago > 60:
                status = MaintenanceStatus.COMPLETED
                completion_date = scheduled + timedelta(days=random.randint(0, 2))
            elif days_ago > 14:
                status = random.choice([MaintenanceStatus.COMPLETED, MaintenanceStatus.IN_PROGRESS])
                completion_date = scheduled + timedelta(days=1) if status == MaintenanceStatus.COMPLETED else None
            else:
                status = MaintenanceStatus.PLANNED
                completion_date = None
            
            maintenance = Maintenance(
                vehicle_id=vehicle.id,
                maintenance_type=random.choice(list(MaintenanceType)),
                status=status,
                scheduled_date=scheduled,
                completion_date=completion_date,
                mileage_at_service=vehicle.current_mileage - random.randint(5000, 30000) if status == MaintenanceStatus.COMPLETED else None,
                description=random.choice([
                    'Плановое ТО: замена масла, фильтров',
                    'Замена тормозных колодок',
                    'Диагностика ходовой части',
                    'Замена масла в АКПП',
                    'Сезонная замена шин',
                    'Ремонт подвески',
                ]),
                work_performed='Работы выполнены в полном объёме' if status == MaintenanceStatus.COMPLETED else None,
                parts_used='Масло, фильтры, колодки' if status == MaintenanceStatus.COMPLETED else None,
                parts_cost=Decimal(parts_cost) if status == MaintenanceStatus.COMPLETED else None,
                labor_cost=Decimal(labor_cost) if status == MaintenanceStatus.COMPLETED else None,
                total_cost=Decimal(parts_cost + labor_cost) if status == MaintenanceStatus.COMPLETED else None,
                service_center=random.choice(SERVICE_CENTERS),
                mechanic_name=random.choice(MECHANICS),
                created_by_id=random.choice(users).id if users else None
            )
            db.session.add(maintenance)
            records_count += 1
    
    db.session.commit()
    print(f'Создано записей ТО: {records_count}')


def main():
    """Основная функция заполнения данных"""
    app = create_app()
    
    with app.app_context():
        print('Создание таблиц...')
        db.create_all()
        
        print('\n=== Заполнение базы данных ===\n')
        
        users = create_users()
        departments = create_departments(users)
        vehicles = create_vehicles(users, departments)
        create_mileage_records(vehicles, users)
        create_maintenance_records(vehicles, users)
        
        print('\n=== База данных заполнена! ===')
        print('\nУчётные записи:')
        print('  chayka_a / 123456 (Администратор - Чайка Алина)')
        print('  kondrashev_a / 123456 (Менеджер - Кондрашев Алексей)')
        print('  pyanov_d / 123456 (Менеджер - Пьянов Денис)')
        print('  oleynik_a / 123456 (Оператор - Олейник Александр)')
        print('  shilin_i / 123456 (Оператор - Шилин Игорь)')
        print('  yakushin_d / 123456 (Оператор - Якушин Даниил)')


if __name__ == '__main__':
    main()
