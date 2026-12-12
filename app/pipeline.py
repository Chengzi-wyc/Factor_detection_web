# -*- coding: utf-8 -*-
"""单因子检测流程，输出前端直接能画的 JSON。"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import backtest, metrics
from .factors import factor_family
from .ic import daily_spearman, horizon_profile, ic_summary
from .market import MarketPanel, forward_return, single_day_return
from .settings import IC_FORWARD_DAYS, N_GROUPS


def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return round(number, 6)


def _nums(values) -> list:
    return [_num(v) for v in values]


def _sample(obj, limit: int):
    """曲线点太多时均匀抽样，首尾保留。"""
    n = len(obj)
    if n <= limit:
        return obj
    return obj.iloc[np.unique(np.linspace(0, n - 1, limit).astype(int))]


def _dates(index) -> list:
    return [pd.Timestamp(d).strftime("%Y-%m-%d") for d in index]


def _group_payload(group_ret: pd.DataFrame) -> tuple[dict, dict]:
    cum = _sample((1 + group_ret.fillna(0)).cumprod() - 1, 500)
    detail = {"dates": _dates(cum.index), "lines": {c: _nums(cum[c]) for c in cum.columns}}

    years = sorted(set(group_ret.index.year))
    annual = {"years": years, "lines": {}}
    for col in group_ret.columns:
        by_year = group_ret[col].groupby(group_ret.index.year).apply(
            lambda s: (1 + s.dropna()).prod() - 1 if s.notna().any() else np.nan
        )
        annual["lines"][col] = _nums(by_year.reindex(years))
    return detail, annual


def _long_short_payload(ls: pd.DataFrame) -> tuple[list, dict]:
    nav = (1 + ls.fillna(0)).cumprod()
    picked = _sample(nav.assign(daily=ls["long_short"]), 800)
    payload = {
        "dates": _dates(picked.index),
        "long": _nums(picked["long"]),
        "short": _nums(picked["short"]),
        "long_short": _nums(picked["long_short"]),
        "daily": _nums(picked["daily"]),
    }
    spark = _nums(_sample(nav["long_short"], 90))
    return spark, payload


def _ic_payload(ic: pd.Series) -> tuple[dict, dict]:
    ic = ic.dropna()
    picked = _sample(pd.DataFrame({"ic": ic, "cum": ic.cumsum()}), 800)
    path = {"dates": _dates(picked.index), "values": _nums(picked["ic"]), "cumulative": _nums(picked["cum"])}

    table = ic.groupby([ic.index.year, ic.index.month]).mean().unstack()
    table = table.reindex(columns=range(1, 13))
    monthly = {
        "years": [int(y) for y in table.index],
        "months": list(range(1, 13)),
        "grid": [_nums(row) for row in table.to_numpy()],
    }
    return path, monthly


def run_factor(name: str, factor: pd.DataFrame, panel: MarketPanel) -> dict:
    factor = factor.reindex(index=panel.calendar, columns=panel.open.columns)
    masked = factor.where(panel.tradable)

    ic = daily_spearman(masked, forward_return(panel.adj_open, IC_FORWARD_DAYS)).dropna()
    summary = ic_summary(ic, IC_FORWARD_DAYS)
    result = {
        "name": name,
        "family": factor_family(name),
        "ic_mean": _num(summary["ic_mean"]),
        "ic_ir": _num(summary["ic_ir"]),
        "ic_pos": _num(summary["ic_pos"]),
        "t_stat": _num(summary["t_stat"]),
        "error": None,
    }
    if ic.empty:
        result["error"] = "区间内没有有效的 IC，检查因子是否有值"
        return result

    daily_ret = single_day_return(panel.adj_open, 1)
    groups = backtest.quantile_groups(masked.where(daily_ret.notna()), N_GROUPS)
    group_ret = backtest.group_returns(groups, daily_ret, N_GROUPS)
    ls = backtest.long_short(group_ret, summary["ic_mean"])
    turnover = backtest.long_turnover(groups, summary["ic_mean"], N_GROUPS)
    perf = metrics.summarize(ls["long_short"])

    detail, annual = _group_payload(group_ret)
    spark, long_short = _long_short_payload(ls)
    ic_path, monthly = _ic_payload(ic)
    result.update({
        "ann_return": _num(perf["ann_return"]),
        "sharpe": _num(perf["sharpe"]),
        "max_dd": _num(perf["max_dd"]),
        "turnover": _num(turnover.mean()) if len(turnover) else None,
        "spark": spark,
        "detail": detail,
        "annual": annual,
        "long_short": long_short,
        "ic_path": ic_path,
        "monthly": monthly,
    })

    profile = horizon_profile(factor, panel)
    result.update({
        "decay": [{"k": p["k"], "ic": _num(p["ic"])} for p in profile["decay"]],
        "autocorr": [{"lag": p["lag"], "value": _num(p["value"])} for p in profile["autocorr"]],
        "ic_half_life": profile["ic_half_life"],
        "ac_half_life": profile["ac_half_life"],
        "ic_threshold": _num(profile["ic_threshold"]),
    })
    return result
