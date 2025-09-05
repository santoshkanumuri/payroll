# Minimal Matrix COSEC client using REST API /event-ta-date

import os
import requests
from datetime import datetime, timedelta
from urllib.parse import urlencode

BASE = os.getenv('COSEC_BASE_URL')
USER = os.getenv('COSEC_USERNAME')
PASS = os.getenv('COSEC_PASSWORD')

class CosecClient:
    def __init__(self, base=BASE, username=USER, password=PASS):
        self.base = base.rstrip('/') if base else ''
        self.auth = (username, password) if username and password else None

    def fetch_logs(self, start: datetime, end: datetime):
        if not self.base:
            raise RuntimeError('COSEC_BASE_URL not set')
        # Matrix expects yyyymmddHHMMSS format
        def fmt(dt):
            return dt.strftime('%d%m%Y%H%M%S')  # adjust if your server expects DDMMYYYY or YYYYMMDD
        params = {
            'action': 'get',
            'date-range': f"{fmt(start)}-{fmt(end)}",
            'field-name': 'UserID,EventDateTime,ENTRYEXITTYPE',
            'format': 'JSON'
        }
        url = f"{self.base}/event-ta-date?action=get;date-range={params['date-range']};field-name={params['field-name']};format=JSON"
        resp = requests.get(url, auth=self.auth, timeout=30)
        resp.raise_for_status()
        return resp.json()

# ── 11) core/utils/attendance.py ─────────────────────────────────────────────

from datetime import datetime, timedelta, time
from django.db import transaction
from django.utils import timezone
from ..models import Employee, AttendanceLog, DailyAttendance, Shift

IN, OUT = 'IN','OUT'

@transaction.atomic
def import_cosec_payload(payload):
    """payload: JSON from CosecClient.fetch_logs()"""
    # Expected JSON format should include list of records with UserID, EventDateTime, ENTRYEXITTYPE
    count = 0
    for row in payload.get('Records', payload if isinstance(payload, list) else []):
        user = str(row.get('UserID') or row.get('UserId') or '').strip()
        ts_raw = row.get('EventDateTime') or row.get('EVENTDATETIME')
        etype = (row.get('ENTRYEXITTYPE') or '').upper() or IN
        if not user or not ts_raw:
            continue
        # Parse common timestamp formats
        for fmt in ('%d/%m/%Y %H:%M:%S', '%Y-%m-%d %H:%M:%S', '%d-%m-%Y %H:%M:%S', '%d%m%Y%H%M%S'):
            try:
                ts = datetime.strptime(str(ts_raw), fmt)
                break
            except ValueError:
                ts = None
        if ts is None:
            continue
        emp = Employee.objects.filter(emp_code=user).first()
        if not emp:
            # Auto-create on first sight (optional)
            emp = Employee.objects.create(emp_code=user, name=f"Emp {user}")
        AttendanceLog.objects.get_or_create(
            employee=emp,
            event_time=timezone.make_aware(ts) if timezone.is_naive(ts) else ts,
            entry_type=etype if etype in (IN,OUT) else IN,
        )
        count += 1
    return count

def rollup_daily_attendance(work_date):
    """Compute DailyAttendance from raw logs for a given date."""
    from django.db.models import Min, Max
    start = timezone.make_aware(datetime.combine(work_date, time.min))
    end = timezone.make_aware(datetime.combine(work_date, time.max))

    employees = Employee.objects.filter(is_active=True)
    for emp in employees:
        day_logs = AttendanceLog.objects.filter(employee=emp, event_time__range=(start,end))
        first_in = day_logs.filter(entry_type=IN).aggregate(Min('event_time'))['event_time__min']
        last_out = day_logs.filter(entry_type=OUT).aggregate(Max('event_time'))['event_time__max']
        present = bool(first_in and last_out and last_out > first_in)
        ot_minutes = 0
        if present:
            shift = Shift.objects.first()  # simple: one shift
            if shift:
                # naive OT calc: if work duration beyond 9 hours, count as OT
                dur = (last_out - first_in).total_seconds() / 60
                std = 9 * 60
                ot_minutes = max(0, int(dur - std))
        da, _ = DailyAttendance.objects.get_or_create(employee=emp, work_date=work_date)
        da.present = present
        da.ot_minutes = ot_minutes
        da.save()