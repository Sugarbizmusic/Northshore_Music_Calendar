"""Paths and dates shared by the scan scripts."""
import os, datetime as dt
from zoneinfo import ZoneInfo
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.environ.get('SCAN_DIR', '/tmp/route1scan')   # downloads and results, outside the repo
PAGES = WORK + '/pages/'
NOW = dt.datetime.now(ZoneInfo('America/New_York')).date()
TODAY = NOW.isoformat()

def year_for(month, day):
    """Year for a listing shown without one: this year unless that is well in the past."""
    try: d = dt.date(NOW.year, month, day)
    except ValueError: return NOW.year + 1
    return NOW.year + 1 if (NOW - d).days > 60 else NOW.year

def months(n):
    """The next n months, starting with this one, as (year, month)."""
    return [(NOW.year + (NOW.month - 1 + i) // 12, (NOW.month - 1 + i) % 12 + 1) for i in range(n)]
