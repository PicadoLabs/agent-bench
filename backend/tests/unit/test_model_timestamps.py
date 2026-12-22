import datetime

from app.storage.models import _utcnow


def test_utcnow_is_timezone_aware_utc():
    now = _utcnow()
    assert now.tzinfo is not None
    assert now.utcoffset() == datetime.timedelta(0)


def test_created_at_default_set_on_insert():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.storage.models import Base, BenchmarkModel

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    try:
        before = _utcnow().replace(tzinfo=None)
        benchmark = BenchmarkModel(id="bm-ts", name="Timestamps", repo_path="/tmp/repo")
        db.add(benchmark)
        db.flush()
        after = _utcnow().replace(tzinfo=None)

        assert benchmark.created_at is not None
        created = benchmark.created_at.replace(tzinfo=None)
        assert before <= created <= after
    finally:
        db.close()
