#!/usr/bin/env python3
"""openclaw-ustc 交互式配置向导。生成 config.json。"""
from __future__ import annotations

import getpass
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
EXAMPLE_PATH = ROOT / "config.example.json"


def prompt(label: str, default: str = "", secret: bool = False) -> str:
    hint = f" [{default}]" if default else ""
    if secret:
        v = getpass.getpass(f"{label}{hint}: ").strip()
    else:
        v = input(f"{label}{hint}: ").strip()
    return v or default


def yn(label: str, default: bool = True) -> bool:
    d = "Y/n" if default else "y/N"
    v = input(f"{label} ({d}): ").strip().lower()
    if not v:
        return default
    return v in ("y", "yes")


def main() -> int:
    print("=" * 50)
    print("  openclaw-ustc 配置向导")
    print("=" * 50)
    print()

    if CONFIG_PATH.exists():
        if not yn(f"⚠️  {CONFIG_PATH} 已存在，覆盖？", default=False):
            print("已取消。")
            return 0

    cfg = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    cfg.pop("_comment", None)

    print("【1/4】USTC 统一身份认证")
    cfg["ustc_username"] = prompt("jAccount 用户名（不带 @）", cfg.get("ustc_username", ""))
    print("   邮箱/CAS 会用到密码；明文存本地 config.json（chmod 600）。")
    print("   如不放心，留空，后续可用环境变量 USTC_MAIL_PASSWORD 注入。")
    pwd = prompt("jAccount 密码（留空跳过）", "", secret=True)
    if pwd:
        cfg["ustc_password"] = pwd
    else:
        cfg.pop("ustc_password", None)

    print()
    print("【2/4】邮箱")
    if cfg.get("ustc_username"):
        default_addr = f"{cfg['ustc_username']}@mail.ustc.edu.cn"
    else:
        default_addr = ""
    cfg.setdefault("mail", {})
    cfg["mail"]["address"] = prompt("邮箱地址", cfg["mail"].get("address") or default_addr)

    print()
    print("【3/4】BB cookie（可后续再配）")
    if yn("现在粘贴 BB cookie 吗？", default=False):
        print("粘贴完整 Cookie 请求头（单行，以 Enter 结束）：")
        c = input().strip()
        if c:
            cfg.setdefault("bb", {})
            cfg["bb"]["cookie"] = c

    print()
    print("【4/4】写入配置")
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    CONFIG_PATH.chmod(0o600)
    print(f"✅ 已写入 {CONFIG_PATH}（权限 600）")

    print()
    print("下一步测试：")
    print("  python3 scripts/ustc_mirror.py status")
    print("  python3 scripts/ustc_mail.py summary")
    print('  python3 scripts/ustc_course_review.py search "线性代数"')
    print("  python3 scripts/ustc_bb.py ddls")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已取消。")
        sys.exit(130)
