from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from utils import now_date_str


def parse_from_text_file(file_path: Path) -> List[Dict[str, str]]:
    """方式A：从手工复制的 txt/md/html/json 文件解析岗位。"""
    suffix = file_path.suffix.lower()
    content = file_path.read_text(encoding="utf-8")

    if suffix in {".json"}:
        return _parse_json_content(content)
    if suffix in {".html", ".htm"}:
        return _parse_html_content(content)
    return _parse_plain_text(content)


def _parse_json_content(content: str) -> List[Dict[str, str]]:
    """解析 JSON 数组或单对象。"""
    data = json.loads(content)
    if isinstance(data, dict):
        data = [data]

    results = []
    for item in data:
        results.append(
            {
                "抓取日期": now_date_str(),
                "岗位标题": str(item.get("岗位标题", item.get("title", ""))),
                "公司名称": str(item.get("公司名称", item.get("company", ""))),
                "薪资范围": str(item.get("薪资范围", item.get("salary", ""))),
                "城市": str(item.get("城市", item.get("city", ""))),
                "区县/商圈": str(item.get("区县/商圈", item.get("district", ""))),
                "工作地点原文": str(item.get("工作地点原文", item.get("location", ""))),
                "经验要求": str(item.get("经验要求", item.get("experience", ""))),
                "学历要求": str(item.get("学历要求", item.get("degree", ""))),
                "公司行业": str(item.get("公司行业", item.get("industry", ""))),
                "公司规模": str(item.get("公司规模", item.get("size", ""))),
                "岗位标签": str(item.get("岗位标签", item.get("tags", ""))),
                "技能关键词": str(item.get("技能关键词", item.get("skills", ""))),
                "岗位链接": str(item.get("岗位链接", item.get("url", ""))),
            }
        )
    return results


def _parse_html_content(content: str) -> List[Dict[str, str]]:
    """从复制的 HTML 片段提取岗位卡片。"""
    soup = BeautifulSoup(content, "html.parser")
    results: List[Dict[str, str]] = []

    # 兼容多种常见 class；若页面结构变化，可在这里补充
    card_selectors = [".job-card-wrapper", ".job-card", ".job-list-item", ".search-job-result li"]
    cards = []
    for sel in card_selectors:
        cards = soup.select(sel)
        if cards:
            break

    for card in cards:
        title_el = card.select_one(".job-title, .job-name, h3, .title")
        company_el = card.select_one(".company-name, .company, .brand-name")
        salary_el = card.select_one(".salary, .red, .job-salary")
        city_el = card.select_one(".job-area, .location, .city")
        exp_degree_el = card.select_one(".tag-list, .job-info, .labels")
        link_el = card.select_one("a[href]")

        tags = [x.get_text(" ", strip=True) for x in card.select(".tag, .labels span, .job-tag")]

        raw_location = city_el.get_text(" ", strip=True) if city_el else ""
        exp_text = exp_degree_el.get_text(" ", strip=True) if exp_degree_el else ""

        results.append(
            {
                "抓取日期": now_date_str(),
                "岗位标题": title_el.get_text(" ", strip=True) if title_el else "",
                "公司名称": company_el.get_text(" ", strip=True) if company_el else "",
                "薪资范围": salary_el.get_text(" ", strip=True) if salary_el else "",
                "城市": raw_location.split("·")[0] if raw_location else "",
                "区县/商圈": raw_location,
                "工作地点原文": raw_location,
                "经验要求": exp_text,
                "学历要求": exp_text,
                "公司行业": "",
                "公司规模": "",
                "岗位标签": "、".join(tags),
                "技能关键词": "、".join(tags),
                "岗位链接": link_el["href"] if link_el and link_el.has_attr("href") else "",
            }
        )

    if not results:
        # 兜底：将全文作为单条岗位粗解析
        results = _parse_plain_text(soup.get_text("\n", strip=True))
    return results


def _parse_plain_text(content: str) -> List[Dict[str, str]]:
    """解析手工粘贴的文本，按空行切块，每块一个岗位。"""
    blocks = [b.strip() for b in content.split("\n\n") if b.strip()]
    results = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue

        title = lines[0] if lines else ""
        company = ""
        salary = ""
        city = ""
        district = ""
        exp = ""
        degree = ""
        link = ""
        tags = []

        for line in lines[1:]:
            if "公司" in line and not company:
                company = line.split(":")[-1].split("：")[-1].strip()
            if any(k in line for k in ["K", "k", "薪资", "元/月"]) and not salary:
                salary = line
            if any(k in line for k in ["贵阳", "南明", "云岩", "观山湖", "花溪", "白云"]) and not city:
                city = "贵阳" if "贵阳" in line else ""
                district = line
            if any(k in line for k in ["经验", "应届", "年"]):
                exp = line
            if any(k in line for k in ["学历", "大专", "本科", "硕士"]):
                degree = line
            if line.startswith("http://") or line.startswith("https://"):
                link = line
            if any(k in line.lower() for k in ["python", "ai", "llm", "自动化", "数据"]):
                tags.append(line)

        results.append(
            {
                "抓取日期": now_date_str(),
                "岗位标题": title,
                "公司名称": company,
                "薪资范围": salary,
                "城市": city,
                "区县/商圈": district,
                "工作地点原文": district,
                "经验要求": exp,
                "学历要求": degree,
                "公司行业": "",
                "公司规模": "",
                "岗位标签": "、".join(tags),
                "技能关键词": "、".join(tags),
                "岗位链接": link,
            }
        )
    return results


def parse_from_playwright(user_data_dir: str = "./.pw_user_data", headless: bool = False) -> List[Dict[str, str]]:
    """
    方式B：手动打开网页后，脚本只读取当前可见页面。
    使用流程：
    1) 自动打开浏览器（保留登录态）
    2) 你手动登录并打开 BOSS 搜索结果页
    3) 回到终端按回车，脚本读取当前页面可见岗位卡片
    """
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(user_data_dir=user_data_dir, headless=headless)
        page = context.new_page()
        page.goto("https://www.zhipin.com/", wait_until="domcontentloaded")
        input("请在打开的浏览器中手动登录并进入岗位列表页，然后按回车开始读取当前页面...\n")

        # 仅读取当前页可见元素，避免批量抓取
        data = page.evaluate(
            """
            () => {
              const cards = Array.from(document.querySelectorAll('.job-card-wrapper, .job-card, .search-job-result li'));
              return cards.slice(0, 50).map(card => {
                const text = (sel) => (card.querySelector(sel)?.innerText || '').trim();
                const href = card.querySelector('a[href]')?.href || '';
                return {
                  title: text('.job-title, .job-name, h3, .title'),
                  company: text('.company-name, .company, .brand-name'),
                  salary: text('.salary, .red, .job-salary'),
                  location: text('.job-area, .location, .city'),
                  info: text('.tag-list, .job-info, .labels'),
                  tags: Array.from(card.querySelectorAll('.tag, .labels span, .job-tag')).map(t => t.innerText.trim()).join('、'),
                  url: href,
                }
              });
            }
            """
        )

        context.close()

    results = []
    for item in data:
        loc = item.get("location", "")
        results.append(
            {
                "抓取日期": now_date_str(),
                "岗位标题": item.get("title", ""),
                "公司名称": item.get("company", ""),
                "薪资范围": item.get("salary", ""),
                "城市": loc.split("·")[0] if loc else "",
                "区县/商圈": loc,
                "工作地点原文": loc,
                "经验要求": item.get("info", ""),
                "学历要求": item.get("info", ""),
                "公司行业": "",
                "公司规模": "",
                "岗位标签": item.get("tags", ""),
                "技能关键词": item.get("tags", ""),
                "岗位链接": item.get("url", ""),
            }
        )
    return results
