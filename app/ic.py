# -*- coding: utf-8 -*-
"""截面 IC、IC 衰减、因子自相关。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .market import MarketPanel, single_day_return
from .settings import MAX_HORIZON, MIN_STOCKS


def daily_spearman(left: pd.DataFrame, right: pd.DataFrame, min_obs: int = MIN_STOCKS) -> pd.Series:
    """逐日截面 Spearman，平均秩处理并列，和 Series.corr(method="spearman") 结果一致。"""
    right = right.reindex(index=left.index, columns=left.columns)
    both = left.notna() & right.notna()
    ra = left.where(both).rank(axis=1)
    rb = right.where(both).rank(axis=1)
    ra = ra.sub(ra.mean(axis=1), axis=0)
    rb = rb.sub(rb.mean(axis=1), axis=0)
    num = (ra * rb).sum(axis=1, min_count=1)
    den = np.sqrt((ra ** 2).sum(axis=1, min_count=1) * (rb ** 2).sum(axis=1, min_count=1))
    corr = num / den.where(den > 0)
    return corr.where(both.sum(axis=1) >= min_obs)


def newey_west_t(series: pd.Series, lags: int) -> float:
    """IC 用的是 N 日累计收益，相邻几天的样本重叠，普通 t 值会偏大，这里用 Newey-West 调整。"""
    x = series.dropna().to_numpy(dtype=float)
    n = len(x)
    if n < 2:
        return np.nan
    e = x - x.mean()
    var = e @ e / n
    for lag in range(1, min(lags, n - 1) + 1):
        weight = 1 - lag / (lags + 1)
        var += 2 * weight * (e[lag:] @ e[:-lag]) / n
    if var <= 0:
        return np.nan
    return float(x.mean() / np.sqrt(var / n))


def ic_summary(ic: pd.Series, overlap: int) -> dict:
    ic = ic.dropna()
    if ic.empty:
        return {"ic_mean": np.nan, "ic_std": np.nan, "ic_ir": np.nan, "ic_pos": np.nan, "t_stat": np.nan, "n": 0}
    std = ic.std()
    return {
        "ic_mean": float(ic.mean()),
        "ic_std": float(std),
        "ic_ir": float(ic.mean() / std) if std > 0 else np.nan,
        "ic_pos": float((ic > 0).mean()),
        "t_stat": newey_west_t(ic, overlap - 1),
        "n": int(len(ic)),
    }


def ic_half_life(ic_by_k: dict) -> str:
    """|IC(K)| 第一次降到 |IC(1)| 一半以下的 K。"""
    v1 = ic_by_k.get(1, np.nan)
    if not np.isfinite(v1):
        return "无法计算"
    threshold = abs(v1) / 2
    for k in range(1, MAX_HORIZON + 1):
        v = ic_by_k.get(k, np.nan)
        if np.isfinite(v) and abs(v) <= threshold:
            return str(k)
    return f">{MAX_HORIZON}"


def autocorr_half_life(ac_by_lag: dict) -> str:
    """截面自相关第一次降到 0.5 以下的 lag。"""
    seen = False
    for lag in range(1, MAX_HORIZON + 1):
        v = ac_by_lag.get(lag, np.nan)
        if not np.isfinite(v):
            continue
        seen = True
        if v <= 0.5:
            return str(lag)
    return f">{MAX_HORIZON}" if seen else "无法计算"


def _mean(series: pd.Series) -> float:
    values = series.replace([np.inf, -np.inf], np.nan).dropna()
    return float(values.mean()) if len(values) else np.nan


def horizon_profile(factor: pd.DataFrame, panel: MarketPanel) -> dict:
    """K = 1..MAX_HORIZON 的单日收益 IC，以及 lag = 1..MAX_HORIZON 的截面自相关。

    IC 只用信号日可买入的样本；自相关看的是因子本身的稳定性，不做过滤。
    """
    signal = factor.notna().any(axis=1)
    dates = factor.index[signal.to_numpy()]
    if len(dates) == 0:
        return {"decay": [], "autocorr": [], "ic_half_life": "无法计算", "ac_half_life": "无法计算", "ic_threshold": None}

    masked = factor.where(panel.tradable).loc[dates]
    ic_by_k, ac_by_lag = {}, {}
    for k in range(1, MAX_HORIZON + 1):
        ic_by_k[k] = _mean(daily_spearman(masked, single_day_return(panel.adj_open, k)))
    for lag in range(1, MAX_HORIZON + 1):
        ac_by_lag[lag] = _mean(daily_spearman(factor.loc[dates], factor.shift(lag)))

    v1 = ic_by_k.get(1, np.nan)
    return {
        "decay": [{"k": k, "ic": v} for k, v in ic_by_k.items()],
        "autocorr": [{"lag": lag, "value": v} for lag, v in ac_by_lag.items()],
        "ic_half_life": ic_half_life(ic_by_k),
        "ac_half_life": autocorr_half_life(ac_by_lag),
        "ic_threshold": abs(v1) / 2 if np.isfinite(v1) else None,
    }
