from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from models import EXCEL_COLUMNS, MANUAL_COLUMNS


def _build_key(df: pd.DataFrame) -> pd.Series:
    """构建去重键：岗位标题+公司名称+链接。"""
    return (
        df["岗位标题"].fillna("").str.strip().str.lower()
        + "|"
        + df["公司名称"].fillna("").str.strip().str.lower()
        + "|"
        + df["岗位链接"].fillna("").str.strip().str.lower()
    )


def load_existing_jobs(excel_path: Path) -> pd.DataFrame:
    """读取已有 Excel 的“全部岗位”工作表。"""
    if not excel_path.exists():
        return pd.DataFrame(columns=EXCEL_COLUMNS)

    try:
        df = pd.read_excel(excel_path, sheet_name="全部岗位", engine="openpyxl")
    except Exception:
        return pd.DataFrame(columns=EXCEL_COLUMNS)

    for col in EXCEL_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[EXCEL_COLUMNS]


def merge_jobs(existing_df: pd.DataFrame, new_rows: List[Dict[str, str]]) -> pd.DataFrame:
    """增量合并新岗位并去重，同时保留人工状态列。"""
    new_df = pd.DataFrame(new_rows)
    if new_df.empty:
        return existing_df.copy()

    for col in EXCEL_COLUMNS:
        if col not in new_df.columns:
            new_df[col] = ""

    new_df = new_df[EXCEL_COLUMNS]

    if existing_df.empty:
        merged = new_df.copy()
        return merged.drop_duplicates(subset=["岗位标题", "公司名称", "岗位链接"], keep="first")

    existing = existing_df.copy()
    existing["_key"] = _build_key(existing)
    new_df["_key"] = _build_key(new_df)

    # 将已有人工状态映射出来，避免覆盖
    manual_map = existing.set_index("_key")[MANUAL_COLUMNS].to_dict(orient="index")

    merged = pd.concat([existing.drop(columns=["_key"]), new_df.drop(columns=["_key"])], ignore_index=True)
    merged = merged.drop_duplicates(subset=["岗位标题", "公司名称", "岗位链接"], keep="first")
    merged["_key"] = _build_key(merged)

    for col in MANUAL_COLUMNS:
        merged[col] = merged.apply(
            lambda r: manual_map.get(r["_key"], {}).get(col, r[col]),
            axis=1,
        )

    return merged.drop(columns=["_key"])


def write_excel(excel_path: Path, df_all: pd.DataFrame) -> None:
    """输出多个工作表：全部/高匹配/可备选/已投递。"""
    df_all = df_all.copy()
    for col in EXCEL_COLUMNS:
        if col not in df_all.columns:
            df_all[col] = ""
    df_all = df_all[EXCEL_COLUMNS]

    df_high = df_all[df_all["匹配等级（高 / 中 / 低）"] == "高"].copy()
    df_mid = df_all[df_all["匹配等级（高 / 中 / 低）"] == "中"].copy()
    df_applied = df_all[df_all["是否已投"].astype(str).str.strip().isin(["是", "已投", "yes", "YES", "Y", "y"])].copy()

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        df_all.to_excel(writer, sheet_name="全部岗位", index=False)
        df_high.to_excel(writer, sheet_name="高匹配岗位", index=False)
        df_mid.to_excel(writer, sheet_name="可备选岗位", index=False)
        df_applied.to_excel(writer, sheet_name="已投递岗位", index=False)
