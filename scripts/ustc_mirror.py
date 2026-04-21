#!/usr/bin/env python3
"""Switch pip / conda / apt / brew to USTC mirrors.

Usage:
    python3 ustc_mirror.py status
    python3 ustc_mirror.py set    {pip|conda|apt|brew|all}
    python3 ustc_mirror.py reset  {pip|conda|apt|brew|all}
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

USTC = "https://mirrors.ustc.edu.cn"

PIP_INDEX = f"{USTC}/pypi/simple"
CONDA_CHANNEL_BASE = f"{USTC}/anaconda/pkgs"
CONDA_CLOUD_BASE = f"{USTC}/anaconda/cloud"
HOMEBREW_BREW_GIT = f"{USTC}/brew.git"
HOMEBREW_CORE_GIT = f"{USTC}/homebrew-core.git"
HOMEBREW_BOTTLE = f"{USTC}/homebrew-bottles"


# ---------- pip ----------

def pip_conf_path() -> Path:
    if platform.system() == "Windows":
        return Path(os.environ.get("APPDATA", "")) / "pip" / "pip.ini"
    return Path.home() / ".pip" / "pip.conf"


def pip_status() -> str:
    p = pip_conf_path()
    if not p.exists():
        return f"pip: 默认源 (pypi.org) — {p} 不存在"
    txt = p.read_text(encoding="utf-8", errors="replace")
    if "mirrors.ustc.edu.cn" in txt:
        return f"pip: ✅ USTC 源 ({p})"
    return f"pip: 其它自定义源 ({p})"


def pip_set() -> None:
    p = pip_conf_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        dedent(
            f"""\
            [global]
            index-url = {PIP_INDEX}
            trusted-host = mirrors.ustc.edu.cn
            """
        ),
        encoding="utf-8",
    )
    print(f"✅ pip → USTC 源 (写入 {p})")


def pip_reset() -> None:
    p = pip_conf_path()
    if p.exists():
        p.unlink()
        print(f"🗑  已删除 {p}（恢复默认 pypi.org）")
    else:
        print("pip 本来就是默认源，无需操作")


# ---------- conda ----------

def condarc_path() -> Path:
    return Path.home() / ".condarc"


def conda_status() -> str:
    p = condarc_path()
    if not p.exists():
        return "conda: 默认源 (.condarc 不存在)"
    txt = p.read_text(encoding="utf-8", errors="replace")
    if "mirrors.ustc.edu.cn" in txt:
        return f"conda: ✅ USTC 源 ({p})"
    return f"conda: 其它自定义源 ({p})"


def conda_set() -> None:
    p = condarc_path()
    p.write_text(
        dedent(
            f"""\
            channels:
              - defaults
            show_channel_urls: true
            default_channels:
              - {CONDA_CHANNEL_BASE}/main
              - {CONDA_CHANNEL_BASE}/free
              - {CONDA_CHANNEL_BASE}/r
              - {CONDA_CHANNEL_BASE}/pro
              - {CONDA_CHANNEL_BASE}/msys2
            custom_channels:
              conda-forge: {CONDA_CLOUD_BASE}
              bioconda: {CONDA_CLOUD_BASE}
              pytorch: {CONDA_CLOUD_BASE}
              nvidia: {CONDA_CLOUD_BASE}
            """
        ),
        encoding="utf-8",
    )
    print(f"✅ conda → USTC 源 (写入 {p})")


def conda_reset() -> None:
    p = condarc_path()
    if p.exists():
        p.unlink()
        print(f"🗑  已删除 {p}")
    else:
        print("conda 本来就是默认源，无需操作")


# ---------- apt ----------

APT_SOURCES = "/etc/apt/sources.list"


def apt_status() -> str:
    if platform.system() != "Linux":
        return "apt: 仅 Linux 可用（当前非 Linux）"
    p = Path(APT_SOURCES)
    if not p.exists():
        return f"apt: {APT_SOURCES} 不存在"
    txt = p.read_text(encoding="utf-8", errors="replace")
    if "mirrors.ustc.edu.cn" in txt:
        return "apt: ✅ USTC 源"
    return "apt: 其它源（非 USTC）"


def _detect_apt_distro() -> tuple[str, str]:
    os_release = Path("/etc/os-release")
    if not os_release.exists():
        return ("ubuntu", "noble")
    data = {}
    for line in os_release.read_text().splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            data[k] = v.strip('"')
    distro = data.get("ID", "ubuntu").lower()
    codename = data.get("VERSION_CODENAME", "noble").lower()
    if distro not in ("ubuntu", "debian"):
        distro = "ubuntu"
    return (distro, codename)


def apt_set() -> None:
    if platform.system() != "Linux":
        print("❌ apt 仅 Linux 可用")
        return
    distro, codename = _detect_apt_distro()
    if distro == "ubuntu":
        content = dedent(
            f"""\
            deb {USTC}/ubuntu/ {codename} main restricted universe multiverse
            deb {USTC}/ubuntu/ {codename}-updates main restricted universe multiverse
            deb {USTC}/ubuntu/ {codename}-backports main restricted universe multiverse
            deb {USTC}/ubuntu/ {codename}-security main restricted universe multiverse
            """
        )
    else:  # debian
        content = dedent(
            f"""\
            deb {USTC}/debian/ {codename} main contrib non-free
            deb {USTC}/debian/ {codename}-updates main contrib non-free
            deb {USTC}/debian-security {codename}-security main contrib non-free
            """
        )
    print(f"⚠️  apt 需要 root 权限。请以 root 运行：")
    print(f"    sudo tee {APT_SOURCES} > /dev/null <<'EOF'")
    print(content, end="")
    print("EOF")
    print("    sudo apt update")


def apt_reset() -> None:
    print("⚠️  apt 还原请手动 sudo cp /etc/apt/sources.list.bak /etc/apt/sources.list 或从备份恢复")


# ---------- Homebrew ----------

def _has(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def brew_status() -> str:
    if not _has("brew"):
        return "brew: 未安装"
    try:
        out = subprocess.check_output(
            ["brew", "--repo"], stderr=subprocess.DEVNULL, text=True
        ).strip()
    except subprocess.CalledProcessError:
        return "brew: 无法检测 (brew --repo 失败)"
    try:
        origin = subprocess.check_output(
            ["git", "-C", out, "remote", "get-url", "origin"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        origin = "(unknown)"
    if "mirrors.ustc.edu.cn" in origin:
        return f"brew: ✅ USTC 源 (origin={origin})"
    return f"brew: 其它源 (origin={origin})"


def _git_remote_set(repo_path: str, url: str) -> None:
    subprocess.check_call(["git", "-C", repo_path, "remote", "set-url", "origin", url])


def brew_set() -> None:
    if not _has("brew"):
        print("❌ brew 未安装")
        return
    brew_repo = subprocess.check_output(["brew", "--repo"], text=True).strip()
    core_repo = subprocess.check_output(
        ["brew", "--repo", "homebrew/core"], text=True
    ).strip() if True else ""
    _git_remote_set(brew_repo, HOMEBREW_BREW_GIT)
    print(f"✅ brew 主仓 → {HOMEBREW_BREW_GIT}")
    if Path(core_repo).exists():
        _git_remote_set(core_repo, HOMEBREW_CORE_GIT)
        print(f"✅ homebrew-core → {HOMEBREW_CORE_GIT}")
    print(f"\n将下列行加入 ~/.zshrc 或 ~/.bashrc 以切换 bottle 源：")
    print(f'    export HOMEBREW_BOTTLE_DOMAIN="{HOMEBREW_BOTTLE}"')


def brew_reset() -> None:
    if not _has("brew"):
        print("❌ brew 未安装")
        return
    brew_repo = subprocess.check_output(["brew", "--repo"], text=True).strip()
    _git_remote_set(brew_repo, "https://github.com/Homebrew/brew.git")
    core_repo = subprocess.check_output(
        ["brew", "--repo", "homebrew/core"], text=True
    ).strip()
    if Path(core_repo).exists():
        _git_remote_set(core_repo, "https://github.com/Homebrew/homebrew-core.git")
    print("✅ Homebrew 已恢复官方源。记得从 shell 配置里移除 HOMEBREW_BOTTLE_DOMAIN。")


# ---------- CLI ----------

ACTIONS = {
    "pip": (pip_status, pip_set, pip_reset),
    "conda": (conda_status, conda_set, conda_reset),
    "apt": (apt_status, apt_set, apt_reset),
    "brew": (brew_status, brew_set, brew_reset),
}


def main() -> int:
    ap = argparse.ArgumentParser(description="USTC 镜像源切换")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp_status = sub.add_parser("status", help="显示当前所有源状态")
    sp_status.add_argument("target", nargs="?", choices=list(ACTIONS), default=None)

    sp_set = sub.add_parser("set", help="切换到 USTC 源")
    sp_set.add_argument("target", choices=list(ACTIONS) + ["all"])

    sp_reset = sub.add_parser("reset", help="还原为默认源")
    sp_reset.add_argument("target", choices=list(ACTIONS) + ["all"])

    args = ap.parse_args()

    if args.cmd == "status":
        targets = [args.target] if args.target else list(ACTIONS)
        for t in targets:
            print(ACTIONS[t][0]())
        return 0

    targets = list(ACTIONS) if args.target == "all" else [args.target]
    idx = 1 if args.cmd == "set" else 2
    for t in targets:
        ACTIONS[t][idx]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
