---
name: ustc-campus
description: |
  中国科学技术大学校园 AI 助手。覆盖 BB 作业 DDL、USTC 邮箱、评课社区、镜像源等校园高频场景。
  触发场景:
  (1) 查 BB 未交作业 / DDL
  (2) 查 USTC 邮箱未读、搜索、发邮件
  (3) 搜 icourse.club 评课、对比老师评分
  (4) 把 pip / conda / apt / brew 切到 mirrors.ustc.edu.cn 源
  触发词: BB, blackboard, 作业, DDL, 截止, 未交, 成绩, 课件, USTC邮箱, 邮件, 未读, 发邮件, 评课, icourse, 老师怎么样, 选课, 评分, 镜像, 换源, pip, conda, apt, brew, mirrors, USTC, 中科大, 科大
version: 0.1.0
license: MIT
---

# 中国科学技术大学校园助手

## 配置

- 配置文件: `config.json`（从 `config.example.json` 复制填写）
- 一键向导: `python3 scripts/setup.py`
- 所有脚本位于 `scripts/`，用 `python3` 执行

---

## 功能 1 — BB 作业 DDL

**触发**: "BB 有啥作业"、"DDL"、"未交作业"、"blackboard"

```bash
python3 scripts/ustc_bb.py ddls              # 列出所有未交作业
python3 scripts/ustc_bb.py ddls --days 7     # 7 天内到期
python3 scripts/ustc_bb.py courses           # 当前学期所有课
```

登录使用 USTC 统一身份认证 (`id.ustc.edu.cn` CAS) → `www.bb.ustc.edu.cn`，cookie 会缓存到 `~/.cache/openclaw-ustc/bb_session`。

---

## 功能 2 — USTC 邮箱

**触发**: "邮箱"、"邮件"、"未读"、"发邮件"

```bash
python3 scripts/ustc_mail.py unread --limit 10
python3 scripts/ustc_mail.py search -k "作业"
python3 scripts/ustc_mail.py summary
python3 scripts/ustc_mail.py send --to xxx@mail.ustc.edu.cn --subject "标题" --body "正文"
```

走 IMAP/SMTP 直连 `mail.ustc.edu.cn`，凭证从 `config.json` 读取。

---

## 功能 3 — icourse.club 评课

**触发**: "评课"、"老师怎么样"、"选课参考"、"评分"

```bash
python3 scripts/ustc_course_review.py search "线性代数"
python3 scripts/ustc_course_review.py teacher "陈发来"
python3 scripts/ustc_course_review.py detail <course_id>
```

> ⚠️ icourse.club 无公开 API，本脚本走 HTML 爬虫；如命中反爬请降低频率或带登录 cookie。

---

## 功能 4 — USTC 镜像换源

**触发**: "换源"、"pip 慢"、"conda 慢"、"USTC 镜像"

```bash
python3 scripts/ustc_mirror.py status            # 查看当前源
python3 scripts/ustc_mirror.py set pip           # 切 pip
python3 scripts/ustc_mirror.py set conda         # 切 conda
python3 scripts/ustc_mirror.py set brew          # 切 Homebrew
python3 scripts/ustc_mirror.py reset pip         # 还原
```

源地址: `https://mirrors.ustc.edu.cn/`

---

## 数据/凭证优先级

所有脚本按以下顺序读取配置：
1. 命令行参数（最高优先级）
2. 环境变量（`USTC_MAIL_PASSWORD` 等）
3. `config.json`
4. `~/.config/openclaw-ustc/config.json`
