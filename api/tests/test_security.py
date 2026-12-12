"""Tests de la protection de l'API : clé d'administration, limite de débit, taille d'upload."""
import pytest
from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.testclient import TestClient

from app.security import RateLimiter, read_upload_limited, require_admin


def _app():
    app = FastAPI()

    @app.post("/admin", dependencies=[Depends(require_admin)])
    def admin():
        return {"ok": True}

    @app.post("/upload")
    async def upload(file: UploadFile = File(...)):
        return {"size": len(await read_upload_limited(file))}

    return TestClient(app)


def test_admin_key_required(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "s3cret")
    client = _app()
    assert client.post("/admin").status_code == 401
    assert client.post("/admin", headers={"X-Admin-Key": "faux"}).status_code == 401
    assert client.post("/admin", headers={"X-Admin-Key": "s3cret"}).status_code == 200


def test_admin_closed_on_render_without_key(monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    monkeypatch.setenv("RENDER", "true")
    assert _app().post("/admin").status_code == 503


def test_admin_open_locally_without_key(monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    monkeypatch.delenv("RENDER", raising=False)
    assert _app().post("/admin").status_code == 200


def test_upload_size_limit(monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_MB", "1")
    client = _app()
    small = client.post("/upload", files={"file": ("a.txt", b"x" * 1000)})
    assert small.json() == {"size": 1000}
    big = client.post("/upload", files={"file": ("b.txt", b"x" * (1024 * 1024 + 1))})
    assert big.status_code == 413


def test_rate_limiter_per_ip_and_daily():
    from fastapi import HTTPException

    limiter = RateLimiter(per_ip=2, window_s=60, daily=3)
    limiter.check("a", now=0)
    limiter.check("a", now=1)
    with pytest.raises(HTTPException) as e:
        limiter.check("a", now=2)
    assert e.value.status_code == 429
    limiter.check("a", now=70)  # fenêtre écoulée pour l'IP a ; total du jour = 3
    with pytest.raises(HTTPException):
        limiter.check("b", now=71)  # plafond quotidien atteint
