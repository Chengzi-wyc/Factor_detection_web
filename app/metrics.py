# -*- coding: utf-8 -*-
"""日收益序列的绩效指标。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .settings import RISK_FREE_RATE, TRADING_DAYS_PER_YEAR


def annual_return(ret: pd.Series) -> float:
    ret = ret.dropna()
    if ret.empty:
        return np.nan
    total = float((1 + ret).prod())
    if total <= 0:
        return -1.0
    return total ** (TRADING_DAYS_PER_YEAR / len(ret)) - 1


def annual_volatility(ret: pd.Series) -> float:
    return float(ret.dropna().std() * np.sqrt(TRADING_DAYS_PER_YEAR))


def sharpe(ret: pd.Series) -> float:
    ret = ret.dropna()
    vol = annual_volatility(ret)
    if not vol or not np.isfinite(vol):
        return np.nan
    return (float(ret.mean()) * TRADING_DAYS_PER_YEAR - RISK_FREE_RATE) / vol


def max_drawdown(ret: pd.Series) -> float:
    ret = ret.dropna()
    if ret.empty:
        return np.nan
    nav = np.concatenate([[1.0], (1 + ret).cumprod().to_numpy()])
    peak = np.maximum.accumulate(nav)
    return float((nav / peak - 1).min())


def summarize(ret: pd.Series) -> dict:
    ret = ret.dropna()
    return {
        "ann_return": annual_return(ret),
        "ann_vol": annual_volatility(ret),
        "sharpe": sharpe(ret),
        "max_dd": max_drawdown(ret),
        "win_rate": float((ret > 0).mean()) if len(ret) else np.nan,
    }
