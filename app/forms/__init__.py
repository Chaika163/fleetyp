"""
Формы приложения
"""
from app.forms.auth import LoginForm, RegistrationForm, ChangePasswordForm
from app.forms.vehicle import VehicleForm, VehicleFilterForm
from app.forms.maintenance import MaintenanceForm, MaintenanceCompleteForm, MaintenanceFilterForm
from app.forms.mileage import MileageForm, MileageFilterForm
from app.forms.user import UserForm, UserEditForm, ProfileForm

__all__ = [
    'LoginForm', 'RegistrationForm', 'ChangePasswordForm',
    'VehicleForm', 'VehicleFilterForm',
    'MaintenanceForm', 'MaintenanceCompleteForm', 'MaintenanceFilterForm',
    'MileageForm', 'MileageFilterForm',
    'UserForm', 'UserEditForm', 'ProfileForm'
]
