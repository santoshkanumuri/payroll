from django.db import models
from django.utils import timezone

class Employee(models.Model):
    emp_code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=128)
    department = models.CharField(max_length=64, blank=True)
    designation = models.CharField(max_length=64, blank=True)
    basic = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    hra = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_allow = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    doj = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.emp_code} - {self.name}"

class Shift(models.Model):
    name = models.CharField(max_length=64, unique=True)
    in_time = models.TimeField()
    out_time = models.TimeField()
    ot_after_minutes = models.PositiveIntegerField(default=0)

class AttendanceLog(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    event_time = models.DateTimeField()
    entry_type = models.CharField(max_length=8, choices=[('IN','IN'),('OUT','OUT')])
    source = models.CharField(max_length=32, default='COSEC')

    class Meta:
        indexes = [
            models.Index(fields=['employee','event_time']),
        ]

class DailyAttendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    work_date = models.DateField()
    present = models.BooleanField(default=False)
    late_minutes = models.PositiveIntegerField(default=0)
    ot_minutes = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('employee','work_date')

class PayrollPeriod(models.Model):
    # format: YYYY-MM
    code = models.CharField(max_length=7, unique=True)
    start = models.DateField()
    end = models.DateField()
    closed = models.BooleanField(default=False)

class Payslip(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    period = models.ForeignKey(PayrollPeriod, on_delete=models.CASCADE)
    working_days = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    presents = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    absents = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    ot_hours = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    gross = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = ('employee','period')

# ── 9) core/admin.py ─────────────────────────────────────────────────────────

from django.contrib import admin
from .models import Employee, Shift, AttendanceLog, DailyAttendance, PayrollPeriod, Payslip

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('emp_code','name','department','designation','is_active')
    search_fields = ('emp_code','name')

admin.site.register(Shift)
admin.site.register(AttendanceLog)
admin.site.register(DailyAttendance)
admin.site.register(PayrollPeriod)
admin.site.register(Payslip)