"""
Сервис отчётов
"""
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

from app import db
from app.models.vehicle import Vehicle, VehicleStatus
from app.models.maintenance import Maintenance, MaintenanceStatus
from app.models.mileage import MileageRecord


class ReportService:
    """Сервис для генерации отчётов"""
    
    @staticmethod
    def get_fleet_report(start_date=None, end_date=None):
        """Отчёт по автопарку"""
        vehicles = Vehicle.query.all()
        
        # Статистика ТО за период
        maintenance_query = Maintenance.query.filter(
            Maintenance.status == MaintenanceStatus.COMPLETED
        )
        if start_date:
            maintenance_query = maintenance_query.filter(Maintenance.completion_date >= start_date)
        if end_date:
            maintenance_query = maintenance_query.filter(Maintenance.completion_date <= end_date)
        
        maintenance_records = maintenance_query.all()
        
        # Статистика пробега за период
        mileage_query = MileageRecord.query
        if start_date:
            mileage_query = mileage_query.filter(MileageRecord.record_date >= start_date)
        if end_date:
            mileage_query = mileage_query.filter(MileageRecord.record_date <= end_date)
        
        mileage_records = mileage_query.all()
        
        # Расчёт затрат
        maintenance_cost = sum(m.total_cost or 0 for m in maintenance_records)
        fuel_cost = sum(m.fuel_cost or 0 for m in mileage_records)
        total_fuel = sum(m.fuel_consumed or 0 for m in mileage_records)
        
        # Расчёт пробега за период
        vehicle_mileage = {}
        for record in mileage_records:
            vid = record.vehicle_id
            if vid not in vehicle_mileage:
                vehicle_mileage[vid] = {'min': record.mileage, 'max': record.mileage}
            else:
                vehicle_mileage[vid]['min'] = min(vehicle_mileage[vid]['min'], record.mileage)
                vehicle_mileage[vid]['max'] = max(vehicle_mileage[vid]['max'], record.mileage)
        
        period_mileage = sum(vm['max'] - vm['min'] for vm in vehicle_mileage.values())
        
        return {
            'period': {'start': start_date, 'end': end_date},
            'vehicles': {
                'total': len(vehicles),
                'active': len([v for v in vehicles if v.status == VehicleStatus.ACTIVE]),
                'in_maintenance': len([v for v in vehicles if v.status == VehicleStatus.IN_MAINTENANCE])
            },
            'maintenance': {
                'count': len(maintenance_records),
                'cost': float(maintenance_cost)
            },
            'fuel': {
                'consumed': total_fuel,
                'cost': float(fuel_cost)
            },
            'mileage': {
                'period': period_mileage,
                'total': sum(v.current_mileage for v in vehicles)
            },
            'total_cost': float(maintenance_cost + fuel_cost)
        }
    
    @staticmethod
    def get_vehicle_report(vehicle_id, start_date=None, end_date=None):
        """Отчёт по конкретному ТС"""
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle:
            return None
        
        # ТО
        maintenance_query = vehicle.maintenance_records
        if start_date:
            maintenance_query = maintenance_query.filter(Maintenance.scheduled_date >= start_date)
        if end_date:
            maintenance_query = maintenance_query.filter(Maintenance.scheduled_date <= end_date)
        
        maintenance_records = maintenance_query.all()
        completed_maintenance = [m for m in maintenance_records if m.status == MaintenanceStatus.COMPLETED]
        
        # Пробег
        mileage_query = vehicle.mileage_records
        if start_date:
            mileage_query = mileage_query.filter(MileageRecord.record_date >= start_date)
        if end_date:
            mileage_query = mileage_query.filter(MileageRecord.record_date <= end_date)
        
        mileage_records = mileage_query.order_by(MileageRecord.record_date.asc()).all()
        
        # Расчёт
        maintenance_cost = sum(m.total_cost or 0 for m in completed_maintenance)
        fuel_cost = sum(m.fuel_cost or 0 for m in mileage_records)
        total_fuel = sum(m.fuel_consumed or 0 for m in mileage_records)
        
        period_mileage = 0
        if mileage_records:
            period_mileage = mileage_records[-1].mileage - mileage_records[0].mileage
        
        avg_fuel_efficiency = None
        if total_fuel and period_mileage:
            avg_fuel_efficiency = (total_fuel / period_mileage) * 100
        
        return {
            'vehicle': vehicle.to_dict(),
            'period': {'start': start_date, 'end': end_date},
            'maintenance': {
                'total': len(maintenance_records),
                'completed': len(completed_maintenance),
                'cost': float(maintenance_cost),
                'records': [m.to_dict() for m in maintenance_records]
            },
            'mileage': {
                'period': period_mileage,
                'current': vehicle.current_mileage,
                'fuel_consumed': total_fuel,
                'fuel_cost': float(fuel_cost),
                'avg_efficiency': avg_fuel_efficiency
            },
            'total_cost': float(maintenance_cost + fuel_cost),
            'prediction': {
                'next_maintenance_date': vehicle.predict_next_maintenance_date(),
                'km_until_maintenance': vehicle.km_until_next_maintenance
            }
        }
    
    @staticmethod
    def export_vehicles_to_excel():
        vehicles = Vehicle.query.order_by(Vehicle.registration_number).all()
        
        wb = Workbook()
        ws = wb.active
        ws.title = 'Автопарк'
        
        # Стили
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='2196F3', end_color='2196F3', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Заголовки
        headers = [
            'Госномер', 'Марка', 'Модель', 'Год', 'Тип', 'Топливо',
            'Статус', 'Пробег (км)', 'Последнее ТО', 'До след. ТО (км)',
            'Ответственный', 'Подразделение'
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center')
        
        # Данные
        for row, vehicle in enumerate(vehicles, 2):
            data = [
                vehicle.registration_number,
                vehicle.brand,
                vehicle.model,
                vehicle.year,
                vehicle.vehicle_type.get_display_name(),
                vehicle.fuel_type.get_display_name(),
                vehicle.status.get_display_name(),
                vehicle.current_mileage,
                vehicle.last_maintenance_date.strftime('%d.%m.%Y') if vehicle.last_maintenance_date else '-',
                vehicle.km_until_next_maintenance,
                vehicle.responsible_user.full_name if vehicle.responsible_user else '-',
                vehicle.department_rel.name if vehicle.department_rel else '-'
            ]
            
            for col, value in enumerate(data, 1):
                cell = ws.cell(row=row, column=col, value=value)
                cell.border = thin_border
        
        # Ширина колонок
        column_widths = [12, 15, 15, 8, 18, 12, 14, 12, 14, 14, 20, 18]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        # Сохранение в буфер
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output
    
    @staticmethod
    def export_maintenance_to_excel(start_date=None, end_date=None):
        """Экспорт истории ТО в Excel"""
        query = Maintenance.query
        if start_date:
            query = query.filter(Maintenance.scheduled_date >= start_date)
        if end_date:
            query = query.filter(Maintenance.scheduled_date <= end_date)
        
        records = query.order_by(Maintenance.scheduled_date.desc()).all()
        
        wb = Workbook()
        ws = wb.active
        ws.title = 'История ТО'
        
        # Стили
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='4CAF50', end_color='4CAF50', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Заголовки
        headers = [
            'Дата', 'ТС', 'Тип ТО', 'Статус', 'Описание',
            'Сервис', 'Стоимость запчастей', 'Стоимость работ', 'Итого'
        ]
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center')
        
        # Данные
        for row, record in enumerate(records, 2):
            data = [
                record.scheduled_date.strftime('%d.%m.%Y') if record.scheduled_date else '-',
                record.vehicle.display_name if record.vehicle else '-',
                record.maintenance_type.get_display_name(),
                record.status.get_display_name(),
                record.description[:50] + '...' if len(record.description or '') > 50 else record.description,
                record.service_center or '-',
                float(record.parts_cost or 0),
                float(record.labor_cost or 0),
                float(record.total_cost or 0)
            ]
            
            for col, value in enumerate(data, 1):
                cell = ws.cell(row=row, column=col, value=value)
                cell.border = thin_border
        
        # Ширина колонок
        column_widths = [12, 25, 18, 14, 40, 20, 16, 16, 12]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output
