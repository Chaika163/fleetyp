"""
Конфигурация приложения Flask
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Базовая конфигурация"""
    
    # Секретный ключ для сессий и CSRF
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'fleet-management-secret-key-2024'
    
    # База данных PostgreSQL
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'postgresql://postgres:123@localhost:5432/fleet_management'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_recycle': 300,
        'pool_pre_ping': True,
    }
    
    # Сессии
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    
    # Настройки почты для уведомлений (отключены)
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.mail.ru'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'noreply@mail.ru'
    
    # Отключение email уведомлений
    MAIL_ENABLED = False
    
    # Настройки ТО
    MAINTENANCE_WARNING_DAYS = 14  # За сколько дней предупреждать о ТО
    MAINTENANCE_WARNING_KM = 1000  # За сколько км предупреждать о ТО
    
    # Настройки пробега
    DEFAULT_DAILY_MILEAGE = 100  # Средний дневной пробег для прогноза
    
    # Пагинация
    ITEMS_PER_PAGE = 20
    
    # Цены на топливо (руб/литр)
    FUEL_PRICES = {
        'petrol_92': 62.10,
        'petrol_95': 67.80,
        'petrol_98': 75.50,
        'diesel': 72.36,
        'gas': 32.00,
        'electric': 0.0,
        'hybrid': 67.80,
    }


class DevelopmentConfig(Config):
    """Конфигурация для разработки"""
    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """Конфигурация для продакшена"""
    DEBUG = False
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    """Конфигурация для тестирования"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
