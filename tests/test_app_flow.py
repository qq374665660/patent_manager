import io
from pathlib import Path

import app as app_module
import database


def _setup_app(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    uploads = tmp_path / "uploads"
    monkeypatch.setattr(database, "DATABASE_PATH", str(db_path))
    monkeypatch.setattr(database, "UPLOAD_FOLDER", str(uploads))
    database.init_db()

    app = app_module.app
    app.config.update({
        "TESTING": True,
        "SCHEDULER_ENABLED": False,
        "UPLOAD_FOLDER": str(uploads),
        "ADMIN_CREDENTIALS": {"username": "admin", "password": "pass"},
        "ALLOWED_EXTENSIONS": {"pdf", "doc", "docx", "xls", "xlsx", "zip", "rar"},
        "MAX_UPLOAD_SIZE": 2 * 1024 * 1024,
    })
    return app, uploads


def _login(client):
    return client.post(
        "/login",
        data={"username": "admin", "password": "pass"},
        follow_redirects=False,
    )


def test_end_to_end_flow(tmp_path, monkeypatch):
    app, uploads = _setup_app(tmp_path, monkeypatch)

    with app.test_client() as client:
        resp = _login(client)
        assert resp.status_code == 302

        data = {
            "application_number": "APP-001",
            "title": "Test Patent",
            "reminder_email": "a@b.com",
            "application_date": "2024-01-01",
        }
        data["file"] = (io.BytesIO(b"%PDF-1.4 test"), "test.pdf")

        resp = client.post(
            "/patent/new",
            data=data,
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        assert resp.status_code in (302, 303)

        patents = database.get_all_patents()
        assert len(patents) == 1
        file_path = patents[0]["file_path"]
        assert file_path
        assert (Path(uploads) / file_path).exists()

        resp = client.get("/export")
        assert resp.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in resp.content_type

        pid = patents[0]["id"]
        resp = client.post(f"/patent/delete/{pid}")
        assert resp.status_code in (302, 303)
        assert not (Path(uploads) / file_path).exists()

        resp = client.get("/patents/due-soon")
        assert resp.status_code == 200


def test_upload_signature_validation(tmp_path, monkeypatch):
    app, _ = _setup_app(tmp_path, monkeypatch)

    with app.test_client() as client:
        resp = _login(client)
        assert resp.status_code == 302

        data = {
            "application_number": "APP-002",
            "title": "Bad File",
            "reminder_email": "a@b.com",
            "application_date": "2024-01-01",
        }
        data["file"] = (io.BytesIO(b"NOTPDF"), "bad.pdf")

        resp = client.post(
            "/patent/new",
            data=data,
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        assert resp.status_code == 200
        assert b"File content does not match extension" in resp.data


def test_pages_use_local_assets(tmp_path, monkeypatch):
    app, _ = _setup_app(tmp_path, monkeypatch)

    with app.test_client() as client:
        login_page = client.get("/login")
        assert login_page.status_code == 200
        login_html = login_page.get_data(as_text=True)
        assert "cdn.jsdelivr.net" not in login_html
        assert "fonts.googleapis.com" not in login_html
        assert "/static/css/ui_compat.css" in login_html
        assert "/static/js/main.js" in login_html

        _login(client)
        dashboard_page = client.get("/dashboard")
        assert dashboard_page.status_code == 200
        dashboard_html = dashboard_page.get_data(as_text=True)
        assert "cdn.jsdelivr.net" not in dashboard_html
        assert "fonts.googleapis.com" not in dashboard_html
        assert "/static/css/ui_compat.css" in dashboard_html
        assert "/static/js/main.js" in dashboard_html
