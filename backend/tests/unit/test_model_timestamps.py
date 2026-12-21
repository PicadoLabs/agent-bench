import datetime

from app.storage.models import _utcnow


def test_utcnow_is_timezone_aware_utc():
    now = _utcnow()
    assert now.tzinfo is not None
    assert now.utcoffset() == datetime.timedelta(0)
