from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render
from datetime import datetime, timedelta, date
import csv
import io
import json

from .models import Employee, Payslip
from .services.cosec_client import CosecClient
from .utils.attendance import import_cosec_payload, rollup_daily_attendance
from .utils.payroll import run_monthly_payroll


def home(request):
    return render(request, 'home.html', {})

@csrf_exempt
def attendance_sync(request):
    """POST body: {"start": "2025-08-01", "end": "2025-08-31"} (ISO dates)"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        body = json.loads(request.body or '{}')
        start = datetime.fromisoformat(body.get('start'))
        end = datetime.fromisoformat(body.get('end'))
    except Exception:
        return JsonResponse({'error': 'Invalid start/end'}, status=400)

    client = CosecClient()
    data = client.fetch_logs(start, end)
    inserted = import_cosec_payload(data)

    # roll-up for each day in range
    d = start.date()
    while d <= end.date():
        rollup_daily_attendance(d)
        d += timedelta(days=1)

    return JsonResponse({'status': 'ok', 'inserted_logs': inserted})

@csrf_exempt
def run_payroll(request):
    """POST body: {"period": "YYYY-MM"} — e.g., {"period":"2025-08"}"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        body = json.loads(request.body or '{}')
        period = body.get('period')
        if not period:
            raise ValueError('period missing')
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

    p = run_monthly_payroll(period)
    return JsonResponse({'status': 'ok', 'period': p.code})


def export_payslips_csv(request, period: str):
    slips = Payslip.objects.select_related('employee', 'period').filter(period__code=period)
    if not slips.exists():
        return JsonResponse({'error': 'No payslips for period'}, status=404)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['EmpCode','Name','Period','Gross','OT Hours','Deductions','Net'])
    for s in slips:
        writer.writerow([
            s.employee.emp_code,
            s.employee.name,
            s.period.code,
            f"{s.gross:.2f}",
            f"{s.ot_hours:.2f}",
            f"{s.deductions:.2f}",
            f"{s.net:.2f}",
        ])

    resp = HttpResponse(output.getvalue(), content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="payslips_{period}.csv"'
    return resp