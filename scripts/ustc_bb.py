#!/usr/bin/env python3
"""USTC BlackBoard (www.bb.ustc.edu.cn) 客户端 — 作业 DDL / 课程列表。

Usage:
    python3 ustc_bb.py ddls        [--days 14]
    python3 ustc_bb.py courses
    python3 ustc_bb.py me

Auth: 本脚本不做完整 CAS 自动化（带 AES 密码加密 + 验证码）。你需要：
  1. 浏览器登录 https://www.bb.ustc.edu.cn/
  2. 打开 DevTools → Network → 任选一个请求 → 复制完整 `Cookie:` 请求头
  3. 存到下列任一处：
     - 环境变量 USTC_BB_COOKIE='<复制的 cookie 字符串>'
     - ~/.cache/openclaw-ustc/bb_cookie.txt （首选单行文件）
     - config.json 里 {"bb": {"cookie": "..."}}

  常见关键 cookie: s_session_id, BbRouter, JSESSIONID, web_client_cache_guid

Cookie 通常 24h~48h 过期，过期后需要重新登录复制。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    print("❌ 需要 requests: pip install requests", file=sys.stderr)
    sys.exit(2)

from _config import cache_dir, get, load_config

BASE = "https://www.bb.ustc.edu.cn"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 openclaw-ustc/0.1"


def _load_cookie(cfg: dict) -> str:
    import os

    if v := os.environ.get("USTC_BB_COOKIE"):
        return v.strip()
    f = cache_dir() / "bb_cookie.txt"
    if f.is_file():
        v = f.read_text(encoding="utf-8").strip()
        if v:
            return v
    if v := get(cfg, "bb", "cookie"):
        return v.strip()
    print(
        "❌ 缺少 BB cookie。请：\n"
        "   1) 浏览器登录 https://www.bb.ustc.edu.cn/\n"
        "   2) DevTools → Network → 随意请求 → 复制 Cookie 请求头\n"
        f"   3) 写入 {cache_dir()/'bb_cookie.txt'}，\n"
        "      或设环境变量 USTC_BB_COOKIE=...",
        file=sys.stderr,
    )
    sys.exit(2)


def _session(cfg: dict) -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": UA,
            "Accept": "application/json, text/plain, */*",
            "Cookie": _load_cookie(cfg),
            "Referer": f"{BASE}/",
        }
    )
    # 禁用自动重定向到 nginx_auth
    return s


def _check_auth(r: requests.Response) -> None:
    # 登录失效时 BB 会 302 到 /nginx_auth/ 或返回 HTML 登录页
    if r.status_code == 302 or (
        "text/html" in r.headers.get("content-type", "") and "nginx_auth" in r.text
    ):
        print(
            "❌ BB cookie 已失效或无权限。请重新登录浏览器复制 Cookie。",
            file=sys.stderr,
        )
        sys.exit(3)


# ---------- commands ----------

def cmd_me(cfg, args) -> int:
    sess = _session(cfg)
    r = sess.get(f"{BASE}/learn/api/public/v1/users/me", timeout=15, allow_redirects=False)
    _check_auth(r)
    r.raise_for_status()
    u = r.json()
    print(f"👤 {u.get('userName','?')}  ({u.get('studentId','-')})")
    print(f"   姓名: {u.get('name',{}).get('given','')} {u.get('name',{}).get('family','')}")
    print(f"   邮箱: {u.get('contact',{}).get('email','-')}")
    print(f"   uuid: {u.get('uuid','-')}")
    return 0


def cmd_courses(cfg, args) -> int:
    sess = _session(cfg)
    url = f"{BASE}/learn/api/public/v1/users/me/courses"
    params = {"limit": 200, "expand": "course"}
    r = sess.get(url, params=params, timeout=20, allow_redirects=False)
    _check_auth(r)
    r.raise_for_status()
    results = r.json().get("results", [])
    if not results:
        print("(无课程)")
        return 0
    # 只展示 available 的当前课
    for m in results:
        c = m.get("course", {}) or {}
        if c.get("availability", {}).get("available") == "No":
            continue
        print(f"[{c.get('courseId','?')}] {c.get('name','?')}")
        print(f"   id: {c.get('id','-')}   role: {m.get('courseRoleId','-')}")
    return 0


def _iso(x: dt.datetime) -> str:
    return x.replace(microsecond=0).isoformat() + "Z"


def cmd_ddls(cfg, args) -> int:
    sess = _session(cfg)
    now = dt.datetime.utcnow()
    until = now + dt.timedelta(days=args.days)
    url = f"{BASE}/learn/api/public/v1/calendars/items"
    params = {"since": _iso(now - dt.timedelta(days=1)), "until": _iso(until), "limit": 500}
    r = sess.get(url, params=params, timeout=20, allow_redirects=False)
    _check_auth(r)
    if r.status_code == 403:
        # 部分 BB 实例禁用公开 calendar v1；回退到私有 endpoint
        return _ddls_fallback(sess, args.days)
    r.raise_for_status()
    items = r.json().get("results", [])
    _print_ddls(items, now, until)
    return 0


def _ddls_fallback(sess, days: int) -> int:
    """Private endpoint: /learn/api/v1/calendars/items (some installs gate v1 public)."""
    now = dt.datetime.utcnow()
    until = now + dt.timedelta(days=days)
    url = f"{BASE}/learn/api/v1/calendars/items"
    params = {"start": int(now.timestamp() * 1000), "end": int(until.timestamp() * 1000)}
    r = sess.get(url, params=params, timeout=20, allow_redirects=False)
    _check_auth(r)
    r.raise_for_status()
    data = r.json()
    items = data if isinstance(data, list) else data.get("results", [])
    _print_ddls(items, now, until)
    return 0


def _parse_when(it: dict) -> dt.datetime | None:
    for k in ("endsOn", "end", "dueDate", "endDate", "startsOn"):
        v = it.get(k)
        if v:
            try:
                return dt.datetime.strptime(str(v)[:19], "%Y-%m-%dT%H:%M:%S")
            except ValueError:
                pass
    return None


def _print_ddls(items, now, until):
    rows = []
    for it in items:
        t = _parse_when(it)
        if not t or t < now - dt.timedelta(days=1):
            continue
        if t > until:
            continue
        title = it.get("title") or it.get("name") or it.get("summary") or "(untitled)"
        course = it.get("courseContext", {}).get("courseName") or it.get("calendarName") or ""
        rows.append((t, title, course))
    rows.sort(key=lambda x: x[0])
    if not rows:
        print("🎉 看起来这段时间没有待办。")
        return
    print(f"📌 未来 {len(rows)} 项待办：\n")
    for t, title, course in rows:
        left = t - now
        days = left.days
        hrs = left.seconds // 3600
        tag = "🔴" if days < 1 else "🟠" if days < 3 else "🟢"
        print(f"{tag} {t.strftime('%m-%d %H:%M')}  (还剩 {days}d{hrs}h)")
        print(f"   {title}")
        if course:
            print(f"   课程: {course}")
        print()


# ---------- setup helper ----------

def cmd_save_cookie(cfg, args) -> int:
    """方便写入 bb_cookie.txt 的辅助命令：`... save-cookie < /tmp/cookie.txt`"""
    data = sys.stdin.read().strip() if args.cookie is None else args.cookie.strip()
    if not data:
        print("❌ 没读到 cookie 内容（用 stdin 或 --cookie 传入）", file=sys.stderr)
        return 2
    f = cache_dir() / "bb_cookie.txt"
    f.write_text(data, encoding="utf-8")
    f.chmod(0o600)
    print(f"✅ 已写入 {f}（权限 600）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="USTC BlackBoard 客户端")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("me", help="当前登录用户")
    sub.add_parser("courses", help="当前学期课程列表")

    p = sub.add_parser("ddls", help="未来 N 天到期作业")
    p.add_argument("--days", type=int, default=14)

    p = sub.add_parser("save-cookie", help="把 cookie 写入 ~/.cache/openclaw-ustc/bb_cookie.txt")
    p.add_argument("--cookie", help="直接传字符串；不传则读 stdin")

    args = ap.parse_args()
    cfg = load_config()
    cmds = {"me": cmd_me, "courses": cmd_courses, "ddls": cmd_ddls, "save-cookie": cmd_save_cookie}
    return cmds[args.cmd](cfg, args)


if __name__ == "__main__":
    sys.exit(main())
