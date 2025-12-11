"""
Инициализация Flask приложения
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
from flask_mail import Mail

from config import config

# Инициализация расширений
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
migrate = Migrate()
mail = Mail()


def create_app(config_name='default'):
    """Фабрика приложений Flask"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Инициализация расширений с приложением
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    
    # Настройка login_manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Пожалуйста, войдите в систему для доступа к этой странице.'
    login_manager.login_message_category = 'warning'
    
    # Регистрация blueprints
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.vehicles import vehicles_bp
    from app.routes.maintenance import maintenance_bp
    from app.routes.mileage import mileage_bp
    from app.routes.notifications import notifications_bp
    from app.routes.reports import reports_bp
    from app.routes.users import users_bp
    from app.routes.api import api_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(vehicles_bp, url_prefix='/vehicles')
    app.register_blueprint(maintenance_bp, url_prefix='/maintenance')
    app.register_blueprint(mileage_bp, url_prefix='/mileage')
    app.register_blueprint(notifications_bp, url_prefix='/notifications')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(users_bp, url_prefix='/users')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Регистрация обработчиков ошибок
    register_error_handlers(app)
    
    # Контекстные процессоры
    register_context_processors(app)
    
    # Инициализация планировщика уведомлений
    with app.app_context():
        from app.services.scheduler_service import init_scheduler
        init_scheduler(app)
    
    return app


def register_error_handlers(app):
    """Регистрация обработчиков ошибок"""
    from flask import render_template
    
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500


def register_context_processors(app):
    """Регистрация контекстных процессоров для шаблонов"""
    from datetime import datetime
    from app.services.notification_service import NotificationService
    
    @app.context_processor
    def utility_processor():
        def get_unread_notifications_count():
            from flask_login import current_user
            if current_user.is_authenticated:
                return NotificationService.get_unread_count(current_user.id)
            return 0
        
        return {
            'now': datetime.utcnow(),
            'get_unread_notifications_count': get_unread_notifications_count
        }
