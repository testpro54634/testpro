from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from app.main import app

def test_liveness_is_available():
    response = TestClient(app).get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_readiness_reports_database_failure(monkeypatch):
    from app import main
    class BrokenConnection:
        def __enter__(self):
            raise OperationalError("SELECT 1", {}, Exception("database unavailable"))
        def __exit__(self, *args):
            return False
    class BrokenEngine:
        def connect(self):
            return BrokenConnection()
    monkeypatch.setattr(main, "engine", BrokenEngine())
    response = TestClient(app).get("/health/ready")
    assert response.status_code == 503
