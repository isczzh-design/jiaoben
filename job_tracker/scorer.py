from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from utils import contains_any, extract_hit_keywords, normalize_text


@dataclass
class ScoreResult:
    ai_score: int
    match_score: int
    match_level: str
    conclusion: str
    reasons: List[str]
    excluded: bool


# 学历等级映射，便于比较最低门槛
DEGREE_RANK = {
    "不限": 0,
    "中专": 1,
    "高中": 1,
    "大专": 2,
    "本科": 3,
    "硕士": 4,
    "博士": 5,
    "985": 3,
    "211": 3,
}


def parse_degree_rank(text: str) -> int:
    """从学历描述中提取大概门槛等级。"""
    t = normalize_text(text)
    max_rank = 0
    for key, rank in DEGREE_RANK.items():
        if normalize_text(key) in t:
            max_rank = max(max_rank, rank)
    return max_rank


def parse_experience_years(text: str) -> Tuple[int, int]:
    """返回经验年限范围(min, max)，解析失败则返回(0, 99)。"""
    t = normalize_text(text)
    if any(k in t for k in ["应届", "经验不限", "无经验", "不限"]):
        return 0, 1

    # 简单处理 1-3年 / 3年以上 / 5年 等常见模式
    digits = [int(x) for x in __import__("re").findall(r"(\d+)", t)]
    if not digits:
        return 0, 99
    if "-" in t or "~" in t:
        if len(digits) >= 2:
            return min(digits[0], digits[1]), max(digits[0], digits[1])
    if "以上" in t or "+" in t:
        return digits[0], 99
    if len(digits) == 1:
        return digits[0], digits[0]
    return min(digits), max(digits)


def score_job(job: Dict[str, str], cfg: Dict) -> ScoreResult:
    """按可维护规则计算 AI 相关度、匹配度与结论。"""
    title = job.get("岗位标题", "")
    desc_text = " ".join([
        title,
        job.get("岗位标签", ""),
        job.get("技能关键词", ""),
        job.get("经验要求", ""),
        job.get("学历要求", ""),
        job.get("工作地点原文", ""),
        job.get("公司行业", ""),
    ])

    include_keywords = cfg.get("include_keywords", [])
    exclude_keywords = cfg.get("exclude_keywords", [])
    city_keywords = cfg.get("city_keywords", [])
    district_keywords = cfg.get("district_keywords", [])
    title_blacklist = cfg.get("title_blacklist", [])

    reasons: List[str] = []
    excluded = False

    # ---------- 基础过滤 ----------
    degree_rank = parse_degree_rank(job.get("学历要求", ""))
    if degree_rank and degree_rank < DEGREE_RANK["大专"]:
        excluded = True
        reasons.append("学历低于大专门槛")

    _, exp_max = parse_experience_years(job.get("经验要求", ""))
    if exp_max > 3:
        reasons.append("经验要求超过3年，已降权")

    if contains_any(title, title_blacklist) or contains_any(desc_text, exclude_keywords):
        excluded = True
        reasons.append("命中排除关键词（销售/客服/行政等）")

    # ---------- AI相关度 ----------
    ai_score = 10
    hit_include = extract_hit_keywords(desc_text, include_keywords)
    ai_score += min(60, len(hit_include) * 6)
    if hit_include:
        reasons.append(f"命中AI/技术关键词: {', '.join(hit_include[:8])}")

    if contains_any(desc_text, ["实施", "交付", "落地", "系统集成", "python", "自动化", "数据处理"]):
        ai_score += 15
        reasons.append("岗位偏实施/自动化/数据处理方向")

    if not hit_include:
        ai_score -= 15
        reasons.append("AI/技术关键词较少")

    ai_score = max(0, min(100, ai_score))

    # ---------- 我的匹配度 ----------
    match_score = 20

    # 学历可投加分
    if degree_rank == 0 or degree_rank == DEGREE_RANK["大专"]:
        match_score += 20
        reasons.append("学历门槛友好（大专可投）")
    elif degree_rank == DEGREE_RANK["本科"]:
        match_score += 8
    elif degree_rank > DEGREE_RANK["本科"]:
        match_score -= 15
        reasons.append("学历门槛较高")

    # 经验匹配
    exp_min, exp_max = parse_experience_years(job.get("经验要求", ""))
    if exp_min <= 1 and exp_max <= 3:
        match_score += 25
        reasons.append("经验要求对应届/初级友好")
    elif exp_max > 3:
        match_score -= 20

    # 地域匹配
    location_text = " ".join([job.get("城市", ""), job.get("区县/商圈", ""), job.get("工作地点原文", "")])
    if contains_any(location_text, city_keywords):
        match_score += 15
        reasons.append("城市匹配贵阳及通勤范围")
    else:
        match_score -= 15
        reasons.append("地点偏离贵阳通勤圈")

    if contains_any(location_text, district_keywords):
        match_score += 10
        reasons.append("命中重点主城区")

    # 方向匹配
    if contains_any(desc_text, ["python", "自动化", "ai", "大模型", "llm", "rag", "数据处理", "接口开发", "系统集成"]):
        match_score += 20

    if contains_any(desc_text, ["算法研究", "科研", "985", "211", "5年", "8年", "10年"]):
        match_score -= 20
        reasons.append("门槛偏高（高学历/高年限）")

    if excluded:
        match_score = min(match_score, 45)

    match_score = max(0, min(100, match_score))

    # ---------- 结论 ----------
    if match_score >= 80:
        match_level = "高"
        conclusion = "建议投递"
    elif match_score >= 60:
        match_level = "中"
        conclusion = "可备选"
    else:
        match_level = "低"
        conclusion = "不建议"

    return ScoreResult(
        ai_score=ai_score,
        match_score=match_score,
        match_level=match_level,
        conclusion=conclusion,
        reasons=reasons,
        excluded=excluded,
    )
