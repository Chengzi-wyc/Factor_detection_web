# -*- coding: utf-8 -*-
"""回测口径和 ClickHouse 连接参数。连接信息都从环境变量读。"""

import os

CLICKHOUSE_HOST = os.environ.get("CLICKHOUSE_HOST", "localhost")
CLICKHOUSE_PORT = int(os.environ.get("CLICKHOUSE_PORT", "8123"))
CLICKHOUSE_USER = os.environ.get("CLICKHOUSE_USER", "default")
CLICKHOUSE_PASSWORD = os.environ.get("CLICKHOUSE_PASSWORD", "")

MARKET_DB = os.environ.get("MARKET_DB", "Market_data")
MARKET_TABLE = os.environ.get("MARKET_TABLE", "data_day")
FACTOR_DB = os.environ.get("FACTOR_DB", "Factor_data")

# 因子频率 -> (列名前缀, 宽表)。没有命中前缀的列都当日频。
FACTOR_TABLES = {
    "60min": ("alpha_60min_", "factor_60min_preprocess_2ema"),
    "30min": ("alpha_30min_", "factor_30min_preprocess_2ema"),
    "15min": ("alpha_15min_", "factor_15min_preprocess_2ema"),
    "5min": ("alpha_05min_", "factor_5min_preprocess_2ema"),
}
DAILY_FAMILY = "日频"
DAILY_TABLE = "factor_day_preprocess"

# 回测口径
IC_FORWARD_DAYS = 5          # IC 用的未来收益天数
N_GROUPS = 10                # 分组数
MIN_STOCKS = 11              # 截面有效股票数少于这个就不算当天的 IC
MAX_HORIZON = 20             # IC 衰减和自相关看到第几天
TRADING_DAYS_PER_YEAR = 244
RISK_FREE_RATE = 0.0

# 次日开盘涨停买不进，这些样本不进 IC 和分组
FILTER_LIMIT_UP = True

DEFAULT_START = "2024-01-01"


def use_demo() -> bool:
    """DEMO=1 时用样例行情，不连 ClickHouse。"""
    return os.environ.get("DEMO", "").strip().lower() in {"1", "true", "yes"}
