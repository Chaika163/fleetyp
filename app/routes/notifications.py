"""
Маршруты для уведомлений
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app.services.notification_service import NotificationService
from app.models.notification import Notification

notifications_bp = Blueprint('notifications', __name__)


@notifications_bp.route('/')
@login_required
def index():
    """Список уведомлений"""
    notifications = NotificationService.get_user_notifications(current_user.id, limit=100)
    unread_count = NotificationService.get_unread_count(current_user.id)
    
    return render_template('notifications/index.html', 
                          notifications=notifications,
                          unread_count=unread_count)


@notifications_bp.route('/unread')
@login_required
def unread():
    """Непрочитанные уведомления"""
    notifications = NotificationService.get_user_notifications(
        current_user.id, 
        unread_only=True
    )
    
    return render_template('notifications/index.html', 
                          notifications=notifications,
                          unread_count=len(notifications),
                          show_unread=True)


@notifications_bp.route('/<int:id>/read', methods=['POST'])
@login_required
def mark_read(id):
    """Отметить как прочитанное"""
    NotificationService.mark_as_read(id, current_user.id)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    
    return redirect(request.referrer or url_for('notifications.index'))


@notifications_bp.route('/read-all', methods=['POST'])
@login_required
def mark_all_read():
    """Отметить все как прочитанные"""
    NotificationService.mark_all_as_read(current_user.id)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    
    flash('Все уведомления отмечены как прочитанные', 'success')
    return redirect(url_for('notifications.index'))


@notifications_bp.route('/api/list')
@login_required
def api_list():
    """API: Список уведомлений"""
    limit = request.args.get('limit', 10, type=int)
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    
    notifications = NotificationService.get_user_notifications(
        current_user.id,
        unread_only=unread_only,
        limit=limit
    )
    
    return jsonify({
        'notifications': [n.to_dict() for n in notifications],
        'unread_count': NotificationService.get_unread_count(current_user.id)
    })
