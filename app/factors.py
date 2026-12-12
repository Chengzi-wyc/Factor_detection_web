# -*- coding: utf-8 -*-
"""因子名到频率、宽表的映射。"""

from .settings import DAILY_FAMILY, DAILY_TABLE, FACTOR_TABLES

FAMILIES = [DAILY_FAMILY, *FACTOR_TABLES.keys()]


def factor_family(name: str) -> str:
    for family, (prefix, _) in FACTOR_TABLES.items():
        if name.startswith(prefix):
            return family
    return DAILY_FAMILY


def factor_table(name: str) -> str:
    family = factor_family(name)
    if family == DAILY_FAMILY:
        return DAILY_TABLE
    return FACTOR_TABLES[family][1]


def family_tables() -> dict:
    tables = {DAILY_FAMILY: DAILY_TABLE}
    tables.update({family: table for family, (_, table) in FACTOR_TABLES.items()})
    return tables
