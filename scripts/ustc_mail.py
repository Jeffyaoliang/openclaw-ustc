#!/usr/bin/env python3
"""USTC 邮箱（mail.ustc.edu.cn）IMAP/SMTP 客户端。

Usage:
    python3 ustc_mail.py unread  [--limit N]
    python3 ustc_mail.py search  -k KEYWORD [--folder INBOX] [--limit N]
    python3 ustc_mail.py summary
    python3 ustc_mail.py send    --to a@b --subject S --body TEXT [--html]
"""
from __future__ import annotations

import argparse
import email
import imaplib
import smtplib
import ssl
import sys
from email.header import decode_header, make_header
from email.message import EmailMessage
from typing import Iterable

from _config import get, load_config


def _decode(raw) -> str:
    if raw is None:
        return ""
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8", errors="replace")
        except Exception:
            raw = raw.decode("latin-1", errors="replace")
    try:
        return str(make_header(decode_header(raw)))
    except Exception:
        return raw


def _creds(cfg):
    addr = get(cfg, "mail", "address", env="USTC_MAIL_ADDRESS") or (
        f"{get(cfg, 'ustc_username')}@mail.ustc.edu.cn"
        if get(cfg, "ustc_username") else None
    )
    pwd = get(cfg, "ustc_password", env="USTC_MAIL_PASSWORD") or get(
        cfg, "mail", "password", env="USTC_MAIL_PASSWORD"
    )
    if not addr or not pwd:
        print(
            "❌ 缺少邮箱凭证：请在 config.json 填 ustc_username+ustc_password，"
            "或设 USTC_MAIL_ADDRESS / USTC_MAIL_PASSWORD 环境变量。",
            file=sys.stderr,
        )
        sys.exit(2)
    return addr, pwd


def _imap_connect(cfg) -> imaplib.IMAP4_SSL:
    host = get(cfg, "mail", "imap_host", default="mail.ustc.edu.cn")
    port = int(get(cfg, "mail", "imap_port", default=993))
    addr, pwd = _creds(cfg)
    m = imaplib.IMAP4_SSL(host, port)
    m.login(addr, pwd)
    return m


def _fetch_headers(m: imaplib.IMAP4_SSL, ids: Iterable[bytes], limit: int):
    out = []
    ids = list(ids)[-limit:][::-1]  # 最新在前
    for num in ids:
        typ, data = m.fetch(num, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
        if typ != "OK" or not data or not data[0]:
            continue
        msg = email.message_from_bytes(data[0][1])
        out.append(
            {
                "id": num.decode(),
                "from": _decode(msg.get("From", "")),
                "subject": _decode(msg.get("Subject", "(无标题)")),
                "date": _decode(msg.get("Date", "")),
            }
        )
    return out


def _print_rows(rows):
    if not rows:
        print("(空)")
        return
    for r in rows:
        print(f"[{r['id']}] {r['date']}")
        print(f"  From: {r['from']}")
        print(f"  Subj: {r['subject']}")
        print()


def cmd_unread(cfg, args):
    with _imap_connect(cfg) as m:
        m.select("INBOX", readonly=True)
        typ, data = m.search(None, "UNSEEN")
        if typ != "OK":
            print("❌ 搜索失败", file=sys.stderr)
            return 1
        ids = data[0].split() if data and data[0] else []
        print(f"未读 {len(ids)} 封，显示最近 {min(len(ids), args.limit)} 封：\n")
        _print_rows(_fetch_headers(m, ids, args.limit))
    return 0


def cmd_search(cfg, args):
    with _imap_connect(cfg) as m:
        m.select(args.folder, readonly=True)
        kw = args.keyword.encode("utf-8")
        # IMAP SEARCH TEXT 要求服务端配合；USTC 邮箱支持 UTF-8 with CHARSET
        typ, data = m.search("UTF-8", "TEXT", kw)
        if typ != "OK":
            # fallback: SUBJECT only, ASCII
            typ, data = m.search(None, "SUBJECT", kw)
        ids = data[0].split() if data and data[0] else []
        print(f"匹配 {len(ids)} 封，显示最近 {min(len(ids), args.limit)} 封：\n")
        _print_rows(_fetch_headers(m, ids, args.limit))
    return 0


def cmd_summary(cfg, args):
    with _imap_connect(cfg) as m:
        typ, data = m.select("INBOX", readonly=True)
        total = int(data[0]) if typ == "OK" else -1
        typ, data = m.search(None, "UNSEEN")
        unread = len(data[0].split()) if typ == "OK" and data and data[0] else 0
        typ, data = m.search(None, "SINCE", _since_date(7))
        week = len(data[0].split()) if typ == "OK" and data and data[0] else 0
    print(f"📬 USTC 邮箱摘要")
    print(f"  INBOX 总数: {total}")
    print(f"  未读: {unread}")
    print(f"  近 7 天新邮件: {week}")
    return 0


def _since_date(days: int) -> str:
    import datetime as _dt

    d = _dt.date.today() - _dt.timedelta(days=days)
    return d.strftime("%d-%b-%Y")


def cmd_send(cfg, args):
    host = get(cfg, "mail", "smtp_host", default="mail.ustc.edu.cn")
    port = int(get(cfg, "mail", "smtp_port", default=465))
    addr, pwd = _creds(cfg)

    msg = EmailMessage()
    msg["From"] = addr
    msg["To"] = args.to
    msg["Subject"] = args.subject
    if args.html:
        msg.set_content(args.body, subtype="plain")
        msg.add_alternative(args.body, subtype="html")
    else:
        msg.set_content(args.body)

    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=ctx) as s:
        s.login(addr, pwd)
        s.send_message(msg)
    print(f"✅ 已发送 → {args.to}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="USTC 邮箱 IMAP/SMTP 客户端")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("unread", help="列未读")
    p.add_argument("--limit", type=int, default=10)

    p = sub.add_parser("search", help="按关键字搜索")
    p.add_argument("-k", "--keyword", required=True)
    p.add_argument("--folder", default="INBOX")
    p.add_argument("--limit", type=int, default=20)

    sub.add_parser("summary", help="邮箱摘要")

    p = sub.add_parser("send", help="发邮件")
    p.add_argument("--to", required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--body", required=True)
    p.add_argument("--html", action="store_true")

    args = ap.parse_args()
    cfg = load_config()
    return {
        "unread": cmd_unread,
        "search": cmd_search,
        "summary": cmd_summary,
        "send": cmd_send,
    }[args.cmd](cfg, args)


if __name__ == "__main__":
    sys.exit(main())
