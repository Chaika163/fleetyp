"""
Скрипт обновления данных: исправление номеров и добавление ТС с ближайшим ТО
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from app import create_app, db
from app.models import (
    Vehicle, Maintenance, MileageRecord,
    VehicleType, FuelType, VehicleStatus, MaintenanceType, MaintenanceStatus
)

# Допустимые буквы для российских номеров (совпадают с латиницей)
VALID_LETTERS = ['А', 'В', 'Е', 'К', 'М', 'Н', 'О', 'Р', 'С', 'Т', 'У', 'Х']

# Правильные номера для ТС
CORRECT_REG_NUMBERS = [
    'А001АА 77', 'В002ВВ 77', 'Е003ЕЕ 77', 'К004КК 77', 'М005ММ 77',
    'Н006НН 77', 'О007ОО 77', 'Р008РР 77', 'С009СС 77', 'Т010ТТ 77',
    'У011УУ 77', 'Х012ХХ 77', 'А013АА 77', 'В014ВВ 77', 'Е015ЕЕ 77',
    'К016КК 77', 'М017ММ 77', 'Н018НН 77', 'О019ОО 77', 'Р020РР 77',
]

# Новые ТС с ближайшим ТО (по пробегу - осталось < 1000 км)
NEW_VEHICLES = [
    {
        'registration_number': 'С021СС 77',
        'vin': 'XWEGJ41EBN0000021',
        'brand': 'LADA',
        'model': 'Vesta SW Cross',
        'year': 2023,
        'color': 'Серый',
        'fuel_type': FuelType.PETROL_95,
        'current_mileage': 49750,  # До ТО 250 км (интервал 10000)
        'last_maintenance_mileage': 40000,
        'days_to_maintenance': 30,
    },
    {
        'registration_number': 'Т022ТТ 77',
        'vin': 'XWEGJ41EBN0000022',
        'brand': 'KIA',
        'model': 'Rio X-Line',
        'year': 2022,
        'color': 'Синий',
        'fuel_type': FuelType.PETROL_95,
        'current_mileage': 59500,  # До ТО 500 км
        'last_maintenance_mileage': 50000,
        'days_to_maintenance': 30,
    },
    {
        'registration_number': 'У023УУ 77',
        'vin': 'XWEGJ41EBN0000023',
        'brand': 'Hyundai',
        'model': 'Creta',
        'year': 2023,
        'color': 'Белый',
        'fuel_type': FuelType.DIESEL,
        'current_mileage': 39200,  # До ТО 800 км
        'last_maintenance_mileage': 30000,
        'days_to_maintenance': 30,
    },
    {
        'registration_number': 'Х024ХХ 77',
        'vin': 'XWEGJ41EBN0000024',
        'brand': 'Geely',
        'model': 'Coolray',
        'year': 2024,
        'color': 'Красный',
        'fuel_type': FuelType.PETROL_95,
        'current_mileage': 19100,  # До ТО 900 км
        'last_maintenance_mileage': 10000,
        'days_to_maintenance': 30,
    },
    {
        'registration_number': 'А025АА 77',
        'vin': 'XWEGJ41EBN0000025',
        'brand': 'Haval',
        'model': 'Jolion',
        'year': 2024,
        'color': 'Чёрный',
        'fuel_type': FuelType.PETROL_92,
        'current_mileage': 10050,  # Превысил на 50 км - требует ТО!
        'last_maintenance_mileage': 0,
        'days_to_maintenance': 30,
    },
]


def update_registration_numbers():
    """Обновление номеров ТС на правильные"""
    vehicles = Vehicle.query.order_by(Vehicle.id).all()
    
    for i, vehicle in enumerate(vehicles):
        if i < len(CORRECT_REG_NUMBERS):
            vehicle.registration_number = CORRECT_REG_NUMBERS[i]
    
    db.session.commit()
    print(f'Обновлено {min(len(vehicles), len(CORRECT_REG_NUMBERS))} номеров ТС')


def add_vehicles_with_upcoming_maintenance():
    """Добавление ТС с ближайшим ТО"""
    today = date.today()
    
    for v_data in NEW_VEHICLES:
        # Проверяем, нет ли уже такого ТС
        existing = Vehicle.query.filter_by(vin=v_data['vin']).first()
        if existing:
            # Обновляем пробег существующего ТС
            existing.current_mileage = v_data['current_mileage']
            existing.last_maintenance_mileage = v_data.get('last_maintenance_mileage', 0)
            print(f'Обновлено ТС {v_data["brand"]} {v_data["model"]}: пробег {v_data["current_mileage"]} км')
            continue
        
        # Рассчитываем дату последнего ТО
        days_to_maintenance = v_data.get('days_to_maintenance', 30)
        maintenance_interval_months = 6
        last_maintenance_date = today - timedelta(days=180 - days_to_maintenance)
        last_mileage = v_data.get('last_maintenance_mileage', v_data['current_mileage'] - 5000)
        
        vehicle = Vehicle(
            registration_number=v_data['registration_number'],
            vin=v_data['vin'],
            brand=v_data['brand'],
            model=v_data['model'],
            year=v_data['year'],
            color=v_data['color'],
            vehicle_type=VehicleType.CAR,
            fuel_type=v_data['fuel_type'],
            status=VehicleStatus.ACTIVE,
            engine_volume=1.6,
            engine_power=123,
            fuel_consumption=7.5,
            current_mileage=v_data['current_mileage'],
            initial_mileage=0,
            last_maintenance_date=last_maintenance_date,
            last_maintenance_mileage=last_mileage,
            maintenance_interval_km=10000,
            maintenance_interval_months=maintenance_interval_months,
            purchase_date=date(v_data['year'], 1, 15),
            department_id=random.randint(1, 5),
            responsible_user_id=random.randint(1, 6),
        )
        
        km_until = 10000 - (v_data['current_mileage'] - last_mileage)
        db.session.add(vehicle)
        print(f'Добавлено ТС: {v_data["brand"]} {v_data["model"]} (до ТО: {km_until} км)')
    
    db.session.commit()


def update_maintenance_costs():
    """Обновление стоимости ТО (убираем нулевые)"""
    MAINTENANCE_COSTS = {
        'budget': (3000, 8000, 2000, 5000),
        'standard': (5000, 15000, 3000, 8000),
        'premium': (15000, 40000, 8000, 20000),
    }
    
    BRAND_CLASS = {
        'LADA': 'budget', 'Geely': 'budget',
        'KIA': 'standard', 'Hyundai': 'standard', 'Haval': 'standard', 'Chery': 'standard',
        'Skoda': 'standard', 'Volkswagen': 'standard',
        'BMW': 'premium', 'Mercedes-Benz': 'premium', 'Audi': 'premium', 'Lexus': 'premium',
    }
    
    maintenances = Maintenance.query.filter(
        (Maintenance.total_cost == 0) | (Maintenance.total_cost == None)
    ).all()
    
    for m in maintenances:
        vehicle = m.vehicle
        brand_class = BRAND_CLASS.get(vehicle.brand, 'standard')
        costs = MAINTENANCE_COSTS[brand_class]
        
        m.parts_cost = Decimal(random.randint(costs[0], costs[1]))
        m.labor_cost = Decimal(random.randint(costs[2], costs[3]))
        m.total_cost = m.parts_cost + m.labor_cost
    
    db.session.commit()
    print(f'Обновлено {len(maintenances)} записей ТО с нулевой стоимостью')


if __name__ == '__main__':
    app = create_app()
    
    with app.app_context():
        print('\n=== Обновление данных ===\n')
        
        # 1. Обновляем номера
        update_registration_numbers()
        
        # 2. Добавляем ТС с ближайшим ТО
        add_vehicles_with_upcoming_maintenance()
        
        # 3. Обновляем нулевые стоимости ТО
        update_maintenance_costs()
        
        print('\n=== Данные обновлены! ===')
