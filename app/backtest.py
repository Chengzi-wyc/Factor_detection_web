# -*- coding: utf-8 -*-
"""分层回测：每日按因子值等分 N 组，组内等权，t+1 开盘买、t+2 开盘卖。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .settings import N_GROUPS


def quantile_groups(factor: pd.DataFrame, n_groups: int = N_GROUPS) -> pd.DataFrame:
    """每天截面等频分组，1 是因子值最小的一组。

    并列值按 rank(method="first") 拆开，结果是确定的；当天股票数不足 n_groups 的日期不分组。
    """
    rank = factor.rank(axis=1, method="first")
    count = factor.notna().sum(axis=1)
    groups = np.floor((rank - 1).mul(n_groups).div(count, axis=0)) + 1
    groups.loc[count < n_groups] = np.nan
    return groups


def group_returns(groups: pd.DataFrame, ret: pd.DataFrame, n_groups: int = N_GROUPS) -> pd.DataFrame:
    ret = ret.reindex_like(groups)
    out = {}
    for g in range(1, n_groups + 1):
        out[f"G{g}"] = ret.where(groups == g).mean(axis=1)
    frame = pd.DataFrame(out)
    return frame.dropna(how="all")


def long_short(group_ret: pd.DataFrame, ic_mean: float) -> pd.DataFrame:
    """IC 为正做多最高组、做空最低组，IC 为负反过来。方向用的是整段样本的 IC 符号。"""
    top, bottom = group_ret.columns[-1], group_ret.columns[0]
    long_col, short_col = (top, bottom) if ic_mean > 0 else (bottom, top)
    return pd.DataFrame({
        "long": group_ret[long_col],
        "short": group_ret[short_col],
        "long_short": group_ret[long_col] - group_ret[short_col],
    })


def long_turnover(groups: pd.DataFrame, ic_mean: float, n_groups: int = N_GROUPS) -> pd.Series:
    """多头组每天换掉的股票比例。"""
    long_group = n_groups if ic_mean > 0 else 1
    held = groups == long_group
    prev = held.shift(1, fill_value=False)
    size = held.sum(axis=1)
    prev_size = size.shift(1)
    stay = (held & prev).sum(axis=1)
    denom = np.maximum(size, prev_size)
    turnover = 1 - stay / denom
    valid = (size > 0) & (prev_size > 0)
    return turnover.where(valid).dropna()
