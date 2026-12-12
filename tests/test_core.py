import numpy as np
import pandas as pd
import pytest

from app.backtest import group_returns, long_short, long_turnover, quantile_groups
from app.ic import autocorr_half_life, daily_spearman, ic_half_life, newey_west_t
from app.market import adjust_factor, build_panel, forward_return, limit_ratio, single_day_return
from app.metrics import max_drawdown

DATES = pd.bdate_range("2024-01-01", periods=6)


def frame(rows, columns=("000001.XSHE", "600000.XSHG")):
    return pd.DataFrame(rows, index=DATES[: len(rows)], columns=list(columns), dtype=float)


def test_daily_spearman_matches_pandas():
    rng = np.random.default_rng(0)
    left = pd.DataFrame(rng.normal(size=(5, 30)))
    right = pd.DataFrame(rng.normal(size=(5, 30)))
    left.iloc[0, :5] = np.nan
    left.iloc[1, :10] = 1.0  # 并列值
    got = daily_spearman(left, right, min_obs=2)
    want = pd.Series([left.iloc[i].corr(right.iloc[i], method="spearman") for i in range(5)])
    assert np.allclose(got.to_numpy(), want.to_numpy())


def test_daily_spearman_min_obs():
    left = pd.DataFrame([[1.0, 2.0, 3.0]])
    right = pd.DataFrame([[1.0, 2.0, 3.0]])
    assert daily_spearman(left, right, min_obs=4).isna().all()
    assert daily_spearman(left, right, min_obs=3).iloc[0] == pytest.approx(1.0)


def test_forward_return_buys_next_open():
    open_ = frame([[10], [11], [12], [13], [14], [15]], columns=["a"])
    ret = forward_return(open_, 2)
    # t=0 信号，t=1 开盘 11 买，t=3 开盘 13 卖
    assert ret.iloc[0, 0] == pytest.approx(13 / 11 - 1)
    assert ret.iloc[-3:, 0].isna().all()
    assert single_day_return(open_, 1).iloc[0, 0] == pytest.approx(12 / 11 - 1)
    assert single_day_return(open_, 3).iloc[0, 0] == pytest.approx(14 / 13 - 1)


def test_adjust_factor_removes_ex_dividend_gap():
    # 第 3 天 10 送 10，前收价从 20 变成 10
    close = frame([[20], [20], [10], [10]], columns=["a"])
    pre_close = frame([[20], [20], [10], [10]], columns=["a"])
    adj = adjust_factor(close, pre_close)
    assert adj["a"].tolist() == [1.0, 1.0, 2.0, 2.0]
    assert (close * adj)["a"].pct_change().iloc[2] == pytest.approx(0.0)


def test_limit_ratio_by_board():
    cols = pd.Index(["600000.XSHG", "300750.XSHE", "688981.XSHG", "830799.BJSE"])
    cal = pd.DatetimeIndex(["2020-08-21", "2020-08-24"])
    ratio = limit_ratio(cols, cal)
    assert ratio.loc["2020-08-21"].tolist() == [0.10, 0.10, 0.20, 0.30]
    assert ratio.loc["2020-08-24"].tolist() == [0.10, 0.20, 0.20, 0.30]


def test_limit_up_open_blocks_previous_signal():
    # 第 2 天一字涨停开盘，第 1 天的信号买不进
    open_ = frame([[10.0], [11.0], [11.5], [11.6]], columns=["600000.XSHG"])
    close = frame([[10.0], [11.0], [11.5], [11.6]], columns=["600000.XSHG"])
    pre_close = frame([[10.0], [10.0], [11.0], [11.5]], columns=["600000.XSHG"])
    panel = build_panel(open_, close, pre_close)
    assert panel.tradable["600000.XSHG"].tolist() == [False, True, True, False]


def test_quantile_groups_equal_size_and_deterministic():
    factor = pd.DataFrame([np.arange(20.0), np.ones(20)])
    groups = quantile_groups(factor, n_groups=5)
    assert (groups.iloc[0].value_counts() == 4).all()
    assert (groups.iloc[1].value_counts() == 4).all()
    assert groups.equals(quantile_groups(factor, n_groups=5))
    assert groups.iloc[0, 0] == 1 and groups.iloc[0, -1] == 5


def test_quantile_groups_skips_thin_days():
    factor = pd.DataFrame([[1.0, 2.0, np.nan, np.nan]])
    assert quantile_groups(factor, n_groups=3).isna().all().all()


def test_long_side_follows_ic_sign():
    group_ret = pd.DataFrame({"G1": [0.01, 0.02], "G2": [0.0, 0.0], "G3": [-0.01, -0.02]})
    neg = long_short(group_ret, ic_mean=-0.03)
    assert neg["long"].tolist() == [0.01, 0.02]
    assert neg["long_short"].tolist() == pytest.approx([0.02, 0.04])

    groups = pd.DataFrame([[1, 1, 3, 3], [1, 3, 1, 3]], dtype=float)
    assert long_turnover(groups, ic_mean=-0.03, n_groups=3).tolist() == [0.5]
    assert long_turnover(groups, ic_mean=0.03, n_groups=3).tolist() == [0.5]


def test_group_returns_equal_weight():
    groups = pd.DataFrame([[1, 1, 2, 2]], dtype=float)
    ret = pd.DataFrame([[0.01, 0.03, -0.01, 0.05]])
    out = group_returns(groups, ret, n_groups=2)
    assert out.iloc[0].tolist() == pytest.approx([0.02, 0.02])


def test_max_drawdown_counts_first_day():
    assert max_drawdown(pd.Series([-0.1, 0.05])) == pytest.approx(-0.1)


def test_half_life():
    assert ic_half_life({1: 0.04, 2: 0.03, 3: 0.019}) == "3"
    assert ic_half_life({1: np.nan}) == "无法计算"
    assert autocorr_half_life({1: 0.9, 2: 0.6, 3: 0.4}) == "3"


def test_newey_west_shrinks_t_for_overlapping_samples():
    rng = np.random.default_rng(1)
    noise = rng.normal(0.02, 0.1, size=400)
    overlapped = pd.Series(np.convolve(noise, np.ones(5) / 5, mode="valid"))
    assert abs(newey_west_t(overlapped, 4)) < abs(newey_west_t(overlapped, 0))
