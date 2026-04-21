# Contributing

## 加新功能

1. 在 `scripts/` 下新增 `ustc_xxx.py`，CLI argparse 风格，子命令和现有脚本一致（`search` / `detail` / `list` 等）。
2. 必要时引入 `requests` / `beautifulsoup4` / `lxml`。
3. 配置从 `scripts/_config.py` 的 `load_config()` 读取；环境变量优先。
4. 在 `SKILL.md` 的触发词列表和功能清单里加一行。
5. 在 `README.md` 的「用法」章节加例子。

## 风格

- Python 3.9+，类型标注可选。
- 不强制测试，但提交前至少手跑一次 `--help`。
- 不要在脚本里硬编码任何个人凭证。
- 避免全局状态：每个脚本能独立 `python3 scripts/xxx.py` 执行。

## 反爬 / 登录敏感功能

- BB、课程评价站等站点有 Cloudflare 或 JS 生成 token 的逻辑。遇到 token 机制时，
  保持「先打到 token 端点，再复用 session」的模式（见 `ustc_course_review.py`）。
- 不要高频轮询。默认所有 CLI 都是「一次调用」，不要加 polling。
- 涉及登录的脚本必须支持「环境变量 → 缓存文件 → config.json」三级 fallback。
