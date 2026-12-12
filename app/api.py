# -*- coding: utf-8 -*-
"""FastAPI 服务。

    uvicorn app.api:app --host 0.0.0.0 --port 8765
"""

from __future__ import annotations

import json
import logging
import os
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db
from .factors import factor_family
from .pipeline import run_factor
from .settings import DEFAULT_START

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "frontend" / "dist"
SAVE_DIR = Path(os.environ.get("SAVE_DIR", ROOT / "saved_results"))

app = FastAPI(title="Factor Lab")
if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

# 每个任务都要整段读一遍行情，排队跑，避免几个任务同时把内存吃满
_executor = ThreadPoolExecutor(max_workers=1)
_jobs: dict[str, dict] = {}
_factor_cache: list[dict] = []
_cache_lock = threading.Lock()


class JobRequest(BaseModel):
    factors: list[str] = Field(default_factory=list)
    start: str = DEFAULT_START
    end: str = ""


def _parse_date(text: str, field: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise HTTPException(400, f"{field} 日期格式应为 YYYY-MM-DD")


def _known_factors() -> list[dict]:
    global _factor_cache
    with _cache_lock:
        if not _factor_cache:
            _factor_cache = db.list_factors(db.get_client())
        return _factor_cache


def _safe_name(name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
    return cleaned[:180] or "unknown"


def _save_result(item: dict) -> None:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    path = SAVE_DIR / f"{_safe_name(item['name'])}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(item, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _load_saved() -> list[dict]:
    if not SAVE_DIR.is_dir():
        return []
    rows = []
    for path in sorted(SAVE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime):
        try:
            rows.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return rows


def _run(job_id: str) -> None:
    job = _jobs[job_id]
    start, end = job["start"], job["end"]
    job["status"] = "running"
    try:
        client = db.get_client()
        job["message"] = "读取行情"
        panel = db.load_market(client, start, end)
        if not panel.adjusted:
            job["warning"] = "行情表没有 pre_close，收益未复权"
        for i, name in enumerate(job["factors"]):
            job["message"] = f"正在回测 {name}"
            try:
                factor = db.load_factor(client, name, start, end)
                item = run_factor(name, factor, panel)
            except Exception as exc:
                log.exception("factor %s failed", name)
                item = {"name": name, "family": factor_family(name), "error": str(exc)}
            item.update(start=start, end=end)
            job["results"].append(item)
            _save_result(item)
            job["done"] = i + 1
        job["status"] = "done"
        job["message"] = "完成"
    except Exception:
        log.exception("job %s failed", job_id)
        job["status"] = "error"
        job["message"] = traceback.format_exc(limit=2)


@app.get("/")
@app.get("/compare")
def index():
    page = DIST / "index.html"
    if not page.exists():
        raise HTTPException(404, "前端还没构建，在 frontend 目录执行 npm install && npm run build")
    return FileResponse(page)


@app.get("/api/factors")
def list_factors():
    try:
        return _known_factors()
    except Exception as exc:
        raise HTTPException(503, f"读取因子列表失败：{exc}")


@app.get("/api/saved")
def list_saved():
    return _load_saved()


@app.post("/api/jobs")
def create_job(body: JobRequest):
    start = _parse_date(body.start or DEFAULT_START, "start")
    end = _parse_date(body.end, "end") if body.end else date.today()
    if start > end:
        raise HTTPException(400, "开始日期晚于结束日期")

    known = {item["name"] for item in _known_factors()}
    picked = list(dict.fromkeys(name for name in body.factors if name in known))
    if not picked:
        raise HTTPException(400, "请至少选择一个因子")

    job_id = uuid.uuid4().hex[:12]
    _jobs[job_id] = {
        "id": job_id,
        "status": "queued",
        "message": "排队中",
        "factors": picked,
        "done": 0,
        "total": len(picked),
        "results": [],
        "start": start.isoformat(),
        "end": end.isoformat(),
    }
    _executor.submit(_run, job_id)
    return {"id": job_id}


@app.get("/api/jobs/{job_id}")
def read_job(job_id: str):
    job = _jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "任务不存在")
    return job
