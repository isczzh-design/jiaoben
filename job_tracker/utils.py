from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List

import yaml


def load_config(config_path: Path) -> Dict[str, Any]:
    """加载 YAML 配置文件。"""
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def now_date_str() -> str:
    """返回 YYYY-MM-DD 格式日期。"""
    return datetime.now().strftime("%Y-%m-%d")


def ensure_dir(path: Path) -> None:
    """确保目录存在。"""
    path.mkdir(parents=True, exist_ok=True)


def normalize_text(text: str) -> str:
    """统一文本以便关键词匹配。"""
    return (text or "").strip().lower()


def contains_any(text: str, keywords: Iterable[str]) -> bool:
    """判断文本是否包含任一关键词。"""
    txt = normalize_text(text)
    return any(normalize_text(k) in txt for k in keywords if k)


def extract_hit_keywords(text: str, keywords: Iterable[str]) -> List[str]:
    """返回文本中命中的关键词列表。"""
    txt = normalize_text(text)
    hits = []
    for k in keywords:
        k_norm = normalize_text(k)
        if not k_norm:
            continue
        if k_norm in txt:
            hits.append(k)
    return sorted(set(hits), key=hits.index)
