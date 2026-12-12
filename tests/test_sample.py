from fastapi.testclient import TestClient

from app import api
from app.pipeline import run_factor
from app.sample import PREVIEW, factor, panel


def test_sample_preview_has_ic_sign():
    data = panel()
    mom = run_factor("mom_20", factor("mom_20"), data)
    rev = run_factor("reversal_5", factor("reversal_5"), data)
    assert mom["error"] is None
    assert rev["error"] is None
    assert mom["ic_mean"] > 0
    assert rev["ic_mean"] < 0
    assert len(mom["decay"]) == 20
    assert len(mom["detail"]["lines"]) == 10


def test_demo_api_serves_saved_sample(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO", "1")
    monkeypatch.setattr(api, "SAVE_DIR", tmp_path)
    with TestClient(api.app) as client:
        factors = client.get("/api/factors")
        assert factors.status_code == 200
        names = {item["name"] for item in factors.json()}
        assert set(PREVIEW) <= names

        saved = client.get("/api/saved")
        assert saved.status_code == 200
        rows = saved.json()
        assert {item["name"] for item in rows} == set(PREVIEW)
        assert all(item["error"] is None for item in rows)
