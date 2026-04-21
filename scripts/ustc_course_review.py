#!/usr/bin/env python3
"""icourse.club (USTC 评课社区) 搜索 + 课程详情。

Usage:
    python3 ustc_course_review.py search <keyword>  [--limit N]
    python3 ustc_course_review.py detail <course_id> [--reviews N]
    python3 ustc_course_review.py teacher <name>    [--limit N]

Note:
  站点需要先 POST /api/search/token 换 token，再 GET /search/?q=&token=。
  本脚本自动处理。icourse.club 有 Cloudflare，请勿高频调用。
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from html import unescape

try:
    import requests
except ImportError:
    print("❌ 需要 requests: pip install requests", file=sys.stderr)
    sys.exit(2)

BASE = "https://icourse.club"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) openclaw-ustc/0.1"

HEADERS = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}

# ---- HTML helpers ----

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def _strip_tags(s: str) -> str:
    return _WS_RE.sub(" ", unescape(_TAG_RE.sub("", s))).strip()


# ---- session + token ----

def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def _get_search_token(sess: requests.Session) -> str:
    sess.get(f"{BASE}/", timeout=10)  # prime cookies
    r = sess.post(
        f"{BASE}/api/search/token",
        headers={"Referer": BASE + "/", "X-Requested-With": "XMLHttpRequest"},
        timeout=10,
    )
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"token endpoint failed: {data}")
    return data["token"]


# ---- parsers ----

# 搜索结果条目：一个 <div class="ud-pd-md dashed"> 块
ITEM_RE = re.compile(
    r'<div class="ud-pd-md dashed">(.*?)</div>\s*</div>\s*</div>',
    re.DOTALL,
)
LINK_RE = re.compile(r'<a class="px16" href="(/course/(\d+)/)">([^<]+)</a>')
SEMESTER_RE = re.compile(r'<span class="small text-muted">([^<]+)</span>')
RATING_RE = re.compile(
    r'<span class="rl-pd-sm h4">([\d.]+)</span>.*?\((\d+)\s*人评价\)',
    re.DOTALL,
)
META_LI_RE = re.compile(r'<li class="right-mg-md">([^<]+)</li>')
PAGE_COUNT_RE = re.compile(r"共\s*(\d+)\s*门课")


def parse_search(html: str) -> dict:
    total = int(m.group(1)) if (m := PAGE_COUNT_RE.search(html)) else 0
    items = []
    for block in ITEM_RE.findall(html):
        link = LINK_RE.search(block)
        if not link:
            continue
        course_id = link.group(2)
        title = _strip_tags(link.group(3))
        sem = _strip_tags(s.group(1)) if (s := SEMESTER_RE.search(block)) else ""
        rating, reviews = None, 0
        if r := RATING_RE.search(block):
            rating = float(r.group(1))
            reviews = int(r.group(2))
        metas = [_strip_tags(m) for m in META_LI_RE.findall(block)]
        items.append(
            {
                "id": course_id,
                "title": title,
                "semester": sem,
                "rating": rating,
                "reviews": reviews,
                "meta": metas,
                "url": f"{BASE}/course/{course_id}/",
            }
        )
    return {"total": total, "items": items}


REVIEW_CONTENT_RE = re.compile(
    r'<div class="review-content ck-content" id="review-content-(\d+)">(.*?)</div>\s*</div>',
    re.DOTALL,
)
DETAIL_TITLE_RE = re.compile(r"<title>([^<]+)</title>")
DETAIL_RATING_RE = re.compile(
    r'<span class="rl-pd-sm h4">([\d.]+)</span>\s*<span class="rl-pd-sm text-muted">\((\d+)\s*人评价\)'
)


def parse_detail(html: str) -> dict:
    title = _strip_tags(t.group(1)) if (t := DETAIL_TITLE_RE.search(html)) else ""
    rating, reviews = None, 0
    if r := DETAIL_RATING_RE.search(html):
        rating = float(r.group(1))
        reviews = int(r.group(2))
    review_items = []
    for rid, body in REVIEW_CONTENT_RE.findall(html):
        text = _strip_tags(body)
        if text:
            review_items.append({"id": rid, "text": text})
    return {"title": title, "rating": rating, "reviews": reviews, "review_items": review_items}


# ---- commands ----

def cmd_search(args) -> int:
    sess = _session()
    token = _get_search_token(sess)
    url = f"{BASE}/search/?q={urllib.parse.quote(args.keyword)}&token={urllib.parse.quote(token)}"
    r = sess.get(url, timeout=15)
    r.raise_for_status()
    res = parse_search(r.text)
    print(f"🔎 匹配 {res['total']} 门课（显示前 {min(args.limit, len(res['items']))} 条）\n")
    for i, it in enumerate(res["items"][: args.limit], 1):
        rating = f"{it['rating']}⭐ ({it['reviews']} 评)" if it["rating"] is not None else "(无评分)"
        print(f"{i}. [{it['id']}] {it['title']}  {rating}")
        if it["semester"]:
            print(f"   最近: {it['semester']}")
        if it["meta"]:
            print(f"   {'  '.join(it['meta'])}")
        print(f"   {it['url']}")
        print()
    return 0


def cmd_detail(args) -> int:
    sess = _session()
    url = f"{BASE}/course/{args.course_id}/"
    r = sess.get(url, timeout=15)
    if r.status_code == 404:
        print(f"❌ 课程 {args.course_id} 不存在", file=sys.stderr)
        return 1
    r.raise_for_status()
    d = parse_detail(r.text)
    print(f"📚 {d['title']}")
    if d["rating"] is not None:
        print(f"   评分: {d['rating']}⭐  ({d['reviews']} 人评价)")
    print(f"   {url}\n")
    print(f"--- 最近 {min(args.reviews, len(d['review_items']))} 条点评 ---")
    for i, rv in enumerate(d["review_items"][: args.reviews], 1):
        t = rv["text"]
        if len(t) > 400:
            t = t[:400] + "…"
        print(f"\n[{i}] (id={rv['id']})")
        print(t)
    return 0


def cmd_teacher(args) -> int:
    # 老师搜索复用 /search/?q=，站点会把老师名作为关键字检索
    args.keyword = args.name
    return cmd_search(args)


def main() -> int:
    ap = argparse.ArgumentParser(description="USTC 评课社区 (icourse.club) 客户端")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("search", help="搜课程")
    p.add_argument("keyword")
    p.add_argument("--limit", type=int, default=10)

    p = sub.add_parser("detail", help="课程详情 + 点评")
    p.add_argument("course_id")
    p.add_argument("--reviews", type=int, default=5)

    p = sub.add_parser("teacher", help="按老师名搜")
    p.add_argument("name")
    p.add_argument("--limit", type=int, default=10)

    args = ap.parse_args()
    return {"search": cmd_search, "detail": cmd_detail, "teacher": cmd_teacher}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
