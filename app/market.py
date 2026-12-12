# -*- coding: utf-8 -*-
"""行情面板：复权开盘价、未来收益、可交易标记。

所有矩阵都是 日期 x 股票 的宽表，日期是行情里的交易日历，shift 按交易日移动。

交易假设：t 日收盘出信号，t+1 开盘买入，t+1+N 开盘卖出。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# 创业板 2020-08-24 起涨跌幅改为 20%
CHINEXT_REFORM = pd.Timestamp("2020-08-24")


@dataclass
class MarketPanel:
    open: pd.DataFrame          # 未复权开盘价
    adj_open: pd.DataFrame      # 后复权开盘价，算收益用
    chg_pct: pd.DataFrame       # 当日涨跌幅
    tradable: pd.DataFrame      # t 日信号在 t+1 开盘能否买入
    adjusted: bool              # 是否拿到了前收价做复权

    @property
    def calendar(self) -> pd.DatetimeIndex:
        return self.open.index


def _clean_price(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.apply(pd.to_numeric, errors="coerce")
    return frame.where(frame > 0)


def adjust_factor(close: pd.DataFrame, pre_close: pd.DataFrame | None) -> pd.DataFrame:
    """后复权因子。除权日 pre_close 会低于上一交易日收盘，两者之比就是当天的复权比例。"""
    if pre_close is None:
        return pd.DataFrame(1.0, index=close.index, columns=close.columns)
    last_close = close.ffill().shift(1)
    ratio = (last_close / pre_close).where(last_close.notna() & pre_close.notna())
    ratio = ratio.replace([np.inf, -np.inf], np.nan).fillna(1.0)
    return ratio.cumprod()


def limit_ratio(columns: pd.Index, calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """按板块给出每只股票每天的涨停幅度。ST 不在这里处理，行情表里已经剔掉了。"""
    codes = pd.Series(columns.astype(str), index=columns).str.extract(r"(\d{6})", expand=False).fillna("")
    star = codes.str.startswith(("688", "689")).to_numpy()
    chinext = codes.str.startswith(("300", "301")).to_numpy()
    bse = codes.str.startswith(("4", "8", "920")).to_numpy()

    base = np.full(len(columns), 0.10)
    base[star] = 0.20
    base[bse] = 0.30
    ratio = np.tile(base, (len(calendar), 1))
    after_reform = (calendar >= CHINEXT_REFORM)[:, None]
    ratio[:, chinext] = np.where(after_reform, 0.20, 0.10)
    return pd.DataFrame(ratio, index=calendar, columns=columns)


def limit_up_open(open_: pd.DataFrame, ref_close: pd.DataFrame) -> pd.DataFrame:
    """开盘价是否已经在涨停价上。涨停价按交易所规则四舍五入到分。"""
    ratio = limit_ratio(open_.columns, open_.index)
    limit_price = np.floor(ref_close * (1 + ratio) * 100 + 0.5) / 100
    return (open_ >= limit_price - 1e-6) & limit_price.notna()


def build_panel(
    open_: pd.DataFrame,
    close: pd.DataFrame,
    pre_close: pd.DataFrame | None = None,
    filter_limit_up: bool = True,
) -> MarketPanel:
    open_ = _clean_price(open_)
    close = _clean_price(close).reindex_like(open_)
    if pre_close is not None:
        pre_close = _clean_price(pre_close).reindex_like(open_)

    factor = adjust_factor(close, pre_close)
    ref_close = pre_close if pre_close is not None else close.ffill().shift(1)
    chg_pct = close / ref_close - 1

    next_open = open_.shift(-1)
    tradable = open_.notna() & next_open.notna()
    if filter_limit_up:
        blocked = limit_up_open(open_, ref_close).shift(-1, fill_value=False)
        tradable &= ~blocked.astype(bool)

    return MarketPanel(
        open=open_,
        adj_open=open_ * factor,
        chg_pct=chg_pct,
        tradable=tradable,
        adjusted=pre_close is not None,
    )


def forward_return(adj_open: pd.DataFrame, n: int) -> pd.DataFrame:
    """t+1 开盘买，t+1+n 开盘卖的累计收益。"""
    ret = adj_open.shift(-1 - n) / adj_open.shift(-1) - 1
    return ret.replace([np.inf, -np.inf], np.nan)


def single_day_return(adj_open: pd.DataFrame, k: int) -> pd.DataFrame:
    """信号日之后第 k 个交易日的单日收益：open(t+1+k) / open(t+k) - 1。k=1 就是持有一天的收益。"""
    ret = adj_open.shift(-1 - k) / adj_open.shift(-k) - 1
    return ret.replace([np.inf, -np.inf], np.nan)
