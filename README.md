# openclaw-ustc

> 中国科学技术大学 AI 校园助手 · Claude Code skill 格式

受 [openclaw-sjtu](https://github.com/xhh678876/openclaw-sjtu) 启发，把 USTC 常用校园服务包成 AI 能直接调的命令。

## v0.1 功能

| # | 功能 | 你只需要说 |
|---|---|---|
| 1 | **📋 BB 作业 DDL** | "BB 还有啥作业没交？" |
| 2 | **📧 USTC 邮箱** | "有没有新邮件？" / "给 xxx 发封邮件" |
| 3 | **⭐ icourse.club 评课** | "线性代数哪个老师好？" |
| 4 | **🪞 USTC 镜像换源** | "帮我把 pip 换成 USTC 源" |

## 安装

```bash
# clone 到 Claude Code 的 skills 目录
git clone https://github.com/YOUR_USERNAME/openclaw-ustc.git \
  ~/.claude/skills/openclaw-ustc

cd ~/.claude/skills/openclaw-ustc
pip install requests

# 一键配置
python3 scripts/setup.py
```

## 用法

### BB DDL

```bash
python3 scripts/ustc_bb.py ddls              # 未来 14 天到期
python3 scripts/ustc_bb.py ddls --days 7
python3 scripts/ustc_bb.py courses
```

**首次使用需要配 cookie**：

1. 浏览器登录 <https://www.bb.ustc.edu.cn/>
2. DevTools → Network → 任意请求 → 右键复制 `Cookie` 请求头
3. 任选一种方式保存：
   ```bash
   # 方式 A: 环境变量
   export USTC_BB_COOKIE='s_session_id=...; BbRouter=...; ...'
   # 方式 B: 写入文件
   mkdir -p ~/.cache/openclaw-ustc
   echo '你复制的 cookie 字符串' > ~/.cache/openclaw-ustc/bb_cookie.txt
   chmod 600 ~/.cache/openclaw-ustc/bb_cookie.txt
   # 方式 C: 写入 config.json 的 bb.cookie
   ```

Cookie 一般 24~48 小时失效，过期后重新复制即可。

> v0.2 计划接入完整 CAS 自动登录（AES 密码加密 + 验证码识别）。

### 邮箱

```bash
python3 scripts/ustc_mail.py unread --limit 10
python3 scripts/ustc_mail.py search -k "作业"
python3 scripts/ustc_mail.py summary
python3 scripts/ustc_mail.py send --to xxx@mail.ustc.edu.cn --subject "标题" --body "正文"
```

### 评课

```bash
python3 scripts/ustc_course_review.py search "线性代数"
python3 scripts/ustc_course_review.py teacher "陈发来"
python3 scripts/ustc_course_review.py detail 13220 --reviews 3
```

### 镜像换源

```bash
python3 scripts/ustc_mirror.py status           # 看当前状态
python3 scripts/ustc_mirror.py set pip          # 切 pip
python3 scripts/ustc_mirror.py set conda        # 切 conda
python3 scripts/ustc_mirror.py set brew         # 切 Homebrew
python3 scripts/ustc_mirror.py set all          # 全切
python3 scripts/ustc_mirror.py reset pip        # 还原
```

## 配置

见 [`config.example.json`](config.example.json)。字段缺失的功能会被跳过，只有邮箱/BB 用到密码。

## Roadmap

- [x] v0.1: BB DDL（cookie 模式）、邮箱、评课、镜像
- [ ] v0.2: CAS 全自动登录、食堂菜单、教学周查询、空教室
- [ ] v0.3: 图书馆、校车时刻、教务通知、USTC 正版软件

## 贡献

欢迎 PR。保持脚本一件一文件、不相互依赖（只共用 `scripts/_config.py`）。

## License

MIT

## 致谢

- [openclaw-sjtu](https://github.com/xhh678876/openclaw-sjtu) — 结构和命名参考
- [USTC 评课社区 icourse.club](https://icourse.club)
- [mirrors.ustc.edu.cn](https://mirrors.ustc.edu.cn)
