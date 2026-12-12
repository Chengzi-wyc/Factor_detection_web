import time

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from app import api
from app.market import build_panel


def _synthetic_panel(n_days: int = 40, n_stocks: int = 20):
    rng = np.random.default_rng(42)
    dates = pd.bdate_range("2024-01-02", periods=n_days)
    cols = [f"{600000 + i}.XSHG" for i in range(n_stocks)]
    rets = rng.normal(0.0005, 0.015, size=(n_days, n_stocks))
    close = pd.DataFrame(10.0 * np.cumprod(1 + rets, axis=0), index=dates, columns=cols)
    open_ = close * (1 + rng.normal(0.0, 0.003, size=(n_days, n_stocks)))
    pre_close = close.shift(1).fillna(10.0)
    panel = build_panel(open_, close, pre_close)
    factor = pd.DataFrame(rng.normal(size=(n_days, n_stocks)), index=dates, columns=cols)
    return panel, factor


def test_api_job_lifecycle(monkeypatch, tmp_path):
    panel, factor = _synthetic_panel()
    monkeypatch.setattr(api, "SAVE_DIR", tmp_path / "saved")
    monkeypatch.setattr(api, "_factor_cache", [{"name": "demo_mom_5", "family": "日频"}])
    monkeypatch.setattr(api.db, "get_client", lambda: object())
    monkeypatch.setattr(api.db, "load_market", lambda client, start, end: panel)
    monkeypatch.setattr(api.db, "load_factor", lambda client, name, start, end: factor)

    client = TestClient(api.app)

    resp = client.get("/api/factors")
    assert resp.status_code == 200
    assert resp.json() == [{"name": "demo_mom_5", "family": "日频"}]

    resp = client.post("/api/jobs", json={"factors": ["demo_mom_5", "unknown"], "start": "2024-01-01", "end": "2024-03-01"})
    assert resp.status_code == 200
    job_id = resp.json()["id"]

    job = None
    for _ in range(40):
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("done", "error"):
            break
        time.sleep(0.05)

    assert job is not None
    assert job["status"] == "done"
    assert job["done"] == 1
    assert len(job["results"]) == 1
    res = job["results"][0]
    assert res["error"] is None
    assert res["ic_mean"] is not None
    assert len(res["decay"]) == 20
    assert len(res["autocorr"]) == 20
    assert len(res["detail"]["lines"]) == 10

    saved = client.get("/api/saved")
    assert saved.status_code == 200
    assert len(saved.json()) == 1
    assert saved.json()[0]["name"] == "demo_mom_5"
