# -*- coding: utf-8 -*-
"""ClickHouse 取数。"""

from __future__ import annotations

import logging

import pandas as pd

from . import settings
from .factors import factor_table, family_tables
from .market import MarketPanel, build_panel

log = logging.getLogger(__name__)


def quote_ident(name: str) -> str:
    return "`" + str(name).replace("`", "``") + "`"


def get_client():
    if not settings.CLICKHOUSE_PASSWORD:
        raise RuntimeError("没有设置环境变量 CLICKHOUSE_PASSWORD")
    import clickhouse_connect

    return clickhouse_connect.get_client(
        host=settings.CLICKHOUSE_HOST,
        port=settings.CLICKHOUSE_PORT,
        username=settings.CLICKHOUSE_USER,
        password=settings.CLICKHOUSE_PASSWORD,
        send_receive_timeout=3600,
    )


def table_columns(client, database: str, table: str) -> dict:
    rows = client.query(
        "SELECT name, type FROM system.columns WHERE database = {db:String} AND table = {tb:String}",
        parameters={"db": database, "tb": table},
    ).result_rows
    return {name: typ for name, typ in rows}


def _wide(raw: pd.DataFrame, column: str) -> pd.DataFrame:
    frame = raw[["dateTime", "securityId", column]].copy()
    frame["dateTime"] = pd.to_datetime(frame["dateTime"]).dt.normalize()
    frame["securityId"] = frame["securityId"].astype(str)
    frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.drop_duplicates(["dateTime", "securityId"], keep="last")
    return frame.set_index(["dateTime", "securityId"])[column].unstack("securityId").sort_index()


def load_market(client, start: str, end: str) -> MarketPanel:
    columns = table_columns(client, settings.MARKET_DB, settings.MARKET_TABLE)
    fields = ["open", "close"]
    has_pre_close = "pre_close" in columns
    if has_pre_close:
        fields.append("pre_close")
    else:
        log.warning("%s.%s 没有 pre_close，收益按未复权价计算", settings.MARKET_DB, settings.MARKET_TABLE)

    sql = f"""
        SELECT toDate(dateTime) AS dateTime, securityId, {", ".join(quote_ident(f) for f in fields)}
        FROM {quote_ident(settings.MARKET_DB)}.{quote_ident(settings.MARKET_TABLE)}
        WHERE dateTime >= {{start:Date}} AND dateTime < addDays({{end:Date}}, 1)
    """
    raw = client.query_df(sql, parameters={"start": start, "end": end})
    if raw is None or raw.empty:
        raise RuntimeError(f"{settings.MARKET_DB}.{settings.MARKET_TABLE} 在 {start} ~ {end} 没有行情")

    open_ = _wide(raw, "open")
    close = _wide(raw, "close")
    pre_close = _wide(raw, "pre_close") if has_pre_close else None
    return build_panel(open_, close, pre_close, filter_limit_up=settings.FILTER_LIMIT_UP)


def load_factor(client, name: str, start: str, end: str) -> pd.DataFrame:
    table = factor_table(name)
    sql = f"""
        SELECT toDate(dateTime) AS dateTime, securityId, {quote_ident(name)} AS value
        FROM {quote_ident(settings.FACTOR_DB)}.{quote_ident(table)}
        WHERE dateTime >= {{start:Date}} AND dateTime < addDays({{end:Date}}, 1)
    """
    raw = client.query_df(sql, parameters={"start": start, "end": end})
    if raw is None or raw.empty:
        raise RuntimeError(f"{table} 在 {start} ~ {end} 没有 {name}")
    return _wide(raw, "value")


def list_factors(client) -> list[dict]:
    """各频率宽表里的数值列就是可选因子。"""
    rows = []
    for family, table in family_tables().items():
        for name, typ in table_columns(client, settings.FACTOR_DB, table).items():
            if name in ("dateTime", "securityId"):
                continue
            if "Float" not in typ and "Int" not in typ and "Decimal" not in typ:
                continue
            if factor_table(name) != table:
                continue
            rows.append({"name": name, "family": family})
    return rows
