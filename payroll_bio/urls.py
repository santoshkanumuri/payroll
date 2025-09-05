from django.contrib import admin
from django.urls import path
from core import views as core_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', core_views.home, name='home'),
    path('api/attendance/sync', core_views.attendance_sync, name='attendance_sync'),
    path('api/payroll/run', core_views.run_payroll, name='run_payroll'),
    path('api/payslips/<str:period>/export', core_views.export_payslips_csv, name='export_payslips'),
]