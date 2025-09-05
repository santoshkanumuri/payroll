import os
from datetime import date, datetime, timedelta
from decimal import Decimal
from django.db import transaction
from ..models import Employee, DailyAttendance, PayrollPeriod, Payslip

WD = int(os.getenv('DEFAULT_WORKING_DAYS', '26'))
OT_RATE = Decimal(os.getenv('OT_RATE_PER_HOUR', '100'))
ABS_DED = Decimal(os.getenv('ABSENT_DEDUCTION_PER_DAY', '500'))

@transaction.atomic
def run_monthly_payroll(period_code: str):
    period = PayrollPeriod.objects.filter(code=period_code).first()
    if not period:
        # derive start/end from code
        y, m = map(int, period_code.split('-'))
        from calendar import monthrange
        start = date(y, m, 1)
        end = date(y, m, monthrange(y, m)[1])
        period = PayrollPeriod.objects.create(code=period_code, start=start, end=end)

    for emp in Employee.objects.filter(is_active=True):
        days = DailyAttendance.objects.filter(employee=emp, work_date__range=(period.start, period.end))
        presents = sum(1 for d in days if d.present)
        absents = (period.end - period.start).days + 1 - presents
        ot_minutes = sum(d.ot_minutes for d in days)
        ot_hours = Decimal(ot_minutes) / Decimal(60)
        gross = Decimal(emp.basic) + Decimal(emp.hra) + Decimal(emp.other_allow)
        # simple proration: per-day deduction for absents
        deductions = ABS_DED * Decimal(absents)
        net = gross + (ot_hours * OT_RATE) - deductions
        Payslip.objects.update_or_create(
            employee=emp,
            period=period,
            defaults={
                'working_days': Decimal(WD),
                'presents': Decimal(presents),
                'absents': Decimal(absents),
                'ot_hours': ot_hours,
                'gross': gross,
                'deductions': deductions,
                'net': net
            }
        )
    period.closed = True
    period.save()
    return period