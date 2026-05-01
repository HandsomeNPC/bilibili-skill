bilibili-skills
├── SKILL.md              # 技能文档（Hermes 技能系统入口）
├── skill.json            # 技能配置 & 参数 schema
├── CLAUDE.md             # Claude/Cursor 代码指引
├── STRUCTURE.md          # 目录结构（本文件）
├── README.md             # 项目 README（中文）
├── LICENSE               # MIT License
├── requirements.txt      # Python 依赖
├── main.py               # CLI 入口 & BilibiliAllInOne 统一接口
├── src/
│   ├── __init__.py       # 包导出
│   ├── auth.py           # 凭证容器 + Credential 工厂
│   ├── utils.py          # URL解析、格式化、工具函数
│   ├── hot_monitor.py    # 热门/热搜/排行监控
│   ├── downloader.py     # 视频下载
│   ├── watcher.py        # 播放量追踪 & 统计对比
│   ├── subtitle.py       # 字幕下载/转换/合并
│   ├── player.py         # 播放地址 & 弹幕
│   ├── publisher.py      # 视频投稿发布
│   ├── login_manager.py  # QR/密码/短信登录
│   ├── video_manager.py  # 稿件管理/收藏/三连
│   ├── comment_ops.py    # 评论列表/发送/管理
│   ├── message_ops.py    # 私信 & 通知
│   └── data_ops.py       # 创作中心数据分析
└── references/
    └── qr-login-architecture.md  # QR登录架构 & 跨进程方案文档