"""Shared config loader for all ustc scripts."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def _candidate_paths() -> list[Path]:
    here = Path(__file__).resolve().parent.parent
    return [
        here / "config.json",
        Path.home() / ".config" / "openclaw-ustc" / "config.json",
    ]


def load_config() -> dict:
    for p in _candidate_paths():
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                print(f"[config] {p} JSON parse error: {e}", file=sys.stderr)
                sys.exit(2)
    return {}


def get(cfg: dict, *keys: str, env: str | None = None, default=None):
    if env and os.environ.get(env):
        return os.environ[env]
    node = cfg
    for k in keys:
        if not isinstance(node, dict) or k not in node:
            return default
        node = node[k]
    return node if node not in (None, "") else default


def cache_dir() -> Path:
    d = Path.home() / ".cache" / "openclaw-ustc"
    d.mkdir(parents=True, exist_ok=True)
    return d
