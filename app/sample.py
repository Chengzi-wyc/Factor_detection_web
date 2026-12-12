# -*- coding: utf-8 -*-
"""样例行情。环境变量 DEMO=1 时接口走这里，不连 ClickHouse。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .factors import factor_family
from .market import MarketPanel, build_panel

N_DAYS = 320
N_STOCKS = 40
SEED = 7

# 启动时先算这几条，打开页面就能看到图。最后一条作为当前因子。
PREVIEW = ("reversal_5", "alpha_60min_rsi", "mom_20")

NAMES = (
    "mom_20",
    "reversal_5",
    "volatility_20",
    "turnover_rank",
    "alpha_60min_rsi",
    "alpha_30min_vwap_dev",
    "alpha_15min_range",
    "alpha_05min_order_flow",
)

# 信号日的 latent 推进随后几个交易日的收益，后面几天递减，衰减曲线才有坡度。
_LOADS = (0.0016, 0.0007, 0.0003)

_world: tuple[MarketPanel, dict[str, pd.DataFrame]] | None = None


def catalog() -> list[dict]:
    return [{"name": name, "family": factor_family(name)} for name in NAMES]


def panel() -> MarketPanel:
    return _get()[0]


def factor(name: str) -> pd.DataFrame:
    frames = _get()[1]
    if name not in frames:
        raise RuntimeError(f"样例里没有 {name}")
    return frames[name].copy()


def market(start: str, end: str) -> MarketPanel:
    full = panel()
    lo, hi = pd.Timestamp(start), pd.Timestamp(end)
    mask = (full.calendar >= lo) & (full.calendar <= hi)
    if not bool(mask.any()):
        raise RuntimeError(f"样例行情在 {start} ~ {end} 没有交易日")
    return MarketPanel(
        open=full.open.loc[mask],
        adj_open=full.adj_open.loc[mask],
        chg_pct=full.chg_pct.loc[mask],
        tradable=full.tradable.loc[mask],
        adjusted=full.adjusted,
    )


def factor_between(name: str, start: str, end: str) -> pd.DataFrame:
    frame = factor(name)
    lo, hi = pd.Timestamp(start), pd.Timestamp(end)
    out = frame.loc[(frame.index >= lo) & (frame.index <= hi)]
    if out.empty:
        raise RuntimeError(f"样例因子 {name} 在 {start} ~ {end} 没有数据")
    return out


def _get() -> tuple[MarketPanel, dict[str, pd.DataFrame]]:
    global _world
    if _world is None:
        _world = _build()
    return _world


def _build() -> tuple[MarketPanel, dict[str, pd.DataFrame]]:
    rng = np.random.default_rng(SEED)
    dates = pd.bdate_range("2024-01-02", periods=N_DAYS)
    cols = [f"{600000 + i}.XSHG" for i in range(22)]
    cols += [f"{i:06d}.XSHE" for i in range(1, 11)]
    cols += [f"{300001 + i}.XSHE" for i in range(N_STOCKS - 32)]

    latent = rng.normal(size=(N_DAYS, N_STOCKS))
    rets = rng.normal(0.0002, 0.012, size=(N_DAYS, N_STOCKS))
    for k, load in enumerate(_LOADS, start=1):
        rets[k:] += load * latent[:-k]

    close = pd.DataFrame(10.0 * np.cumprod(1 + rets, axis=0), index=dates, columns=cols)
    open_ = close * (1 + rng.normal(0.0, 0.0015, size=close.shape))
    pre_close = close.shift(1)
    pre_close.iloc[0] = close.iloc[0]
    built = build_panel(open_, close, pre_close)

    base = pd.DataFrame(latent, index=dates, columns=cols)
    noise = pd.DataFrame(rng.normal(size=latent.shape), index=dates, columns=cols)
    frames = {
        "mom_20": (0.85 * base + 0.25 * noise).rolling(6, min_periods=1).mean(),
        "reversal_5": (-0.8 * base + 0.3 * noise).rolling(2, min_periods=1).mean(),
        "volatility_20": noise.abs().rolling(10, min_periods=1).mean(),
        "turnover_rank": noise.rolling(4, min_periods=1).mean(),
        "alpha_60min_rsi": (0.55 * base + 0.5 * noise).rolling(3, min_periods=1).mean(),
        "alpha_30min_vwap_dev": (0.35 * base + 0.7 * noise).rolling(2, min_periods=1).mean(),
        "alpha_15min_range": -0.25 * base + 0.8 * noise,
        "alpha_05min_order_flow": 0.15 * base + noise,
    }
    return built, frames
