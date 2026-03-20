import database


def _init_tmp_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    uploads = tmp_path / "uploads"
    monkeypatch.setattr(database, "DATABASE_PATH", str(db_path))
    monkeypatch.setattr(database, "UPLOAD_FOLDER", str(uploads))
    database.init_db()


def test_reminder_log_roundtrip(tmp_path, monkeypatch):
    _init_tmp_db(tmp_path, monkeypatch)
    database.log_reminder_sent(1, "2024-01-01", 7)
    assert database.reminder_sent_on_date(1, "2024-01-01") is True
    assert database.reminder_sent_for_days_before(1, 7) is True
