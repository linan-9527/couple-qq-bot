# 💕 AI 情侣 QQ Bot

> 用真实聊天记录+AI，让你的伴侣以 QQ Bot 的形式随时陪你聊天。

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-green.svg)](https://www.python.org/)
[![NoneBot2](https://img.shields.io/badge/NoneBot-2.3+-red.svg)](https://github.com/nonebot/nonebot2)

---

## ✨ 功能

- 💬 **AI 角色扮演** — 基于 DeepSeek/Ollama 等大模型驱动
- 📊 **聊天记录学习** — 导入 QQ 聊天记录，自动分析 TA 的说话风格
- 🎭 **多人格切换** — 预设+自定义，一键切换不同的说话风格
- 🧠 **上下文记忆** — 记住最近的对话，不是金鱼脑
- ⏰ **定时消息** — Cron 表达式，早安晚安自动发
- 🐳 **Docker 部署** — 一键启动
- 🌐 **私聊+群聊** — 私聊全响应，群聊 @触发

---

## 🚀 快速开始

### 1. 准备工作

- Python 3.10+
- 一个 QQ 小号（**不要用大号，有封号风险**）
- DeepSeek API Key（[免费注册](https://platform.deepseek.com/)，¥1起充）

### 2. 安装依赖

```bash
git clone https://github.com/your-username/couple-qq-bot.git
cd couple-qq-bot
pip install -r requirements.txt
```

### 3. 配置

```bash
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key 和 QQ 号
```

### 4. 安装 LLOneBot（QQ 协议适配）

- 下载 [LLOneBot](https://github.com/LLOneBot/LLOneBot/releases)
- 安装到 NTQQ → 启动正向 WebSocket（端口 3001）
- 详见 [部署指南](docs/DEPLOY.md)

### 5. 启动

```bash
python bot.py
```

### 6. 上传聊天记录（让 AI 更像 TA）

```bash
# 用 PC QQ 导出和 TA 的聊天记录 (.txt 格式)
# 放到 chat_logs/ 目录
python scripts/parse_chat.py chat_logs/你和TA的聊天记录.txt
```

---

## 🎭 内置人格

| 人格 | 风格 | 适合 |
|:--|:--|:--|
| `sweet_couple` | 温柔甜蜜 | 日常陪伴 |
| `tsundere_gf` | 傲娇女友 | 可爱毒舌 |
| `gentle_bf` | 温柔男友 | 体贴暖心 |
| `custom_*` | 从聊天记录学习 | **最像真人** ⭐ |

---

## 📋 命令列表

| 命令 | 说明 |
|:--|:--|
| `/bot 帮助` | 显示帮助 |
| `/bot 状态` | 查看 Bot 状态 |
| `/bot 人格列表` | 查看可用人格 |
| `/bot 切换人格 <名称>` | 切换人格 |
| `/bot 清空记忆` | 清空聊天上下文 |
| `/bot 定时列表` | 查看定时消息 |
| `/bot 添加定时 <cron> <目标> <内容>` | 添加定时消息 |
| `/bot 删除定时 <id>` | 删除定时 |
| `/bot 禁用定时 <id>` | 禁用定时 |

---

## 🏗️ 项目结构

```
couple-qq-bot/
├── bot.py                          # 入口
├── src/ex_gf_bot/
│   ├── config.py                   # 配置管理
│   ├── plugins/
│   │   ├── chat.py                 # 聊天插件（核心）
│   │   ├── scheduler.py            # 定时消息
│   │   └── admin.py                # 管理命令
│   ├── ai/
│   │   ├── base.py                 # AI 后端抽象
│   │   ├── deepseek.py             # DeepSeek 实现
│   │   ├── openai_compat.py        # OpenAI 兼容
│   │   ├── ollama.py               # 本地 Ollama（免费）
│   │   └── factory.py              # 后端工厂
│   ├── memory/
│   │   └── store.py                # 对话记忆
│   └── personality/
│       ├── manager.py              # 人格管理器
│       └── presets/                # 人格预设（YAML）
├── scripts/
│   └── parse_chat.py               # 🌟 聊天记录分析器
├── chat_logs/                      # 放导出的聊天记录
├── docs/
│   ├── DEPLOY.md                   # 部署指南
│   └── CUSTOMIZE.md                # 自定义指南
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 🤖 AI 后端对比

| 后端 | 费用 | 中文效果 | 速度 | 需要 |
|:--|:--|:--|:--|:--|
| **DeepSeek** | ¥1/百万token | ⭐⭐⭐⭐⭐ | 快 | API Key |
| Ollama (Qwen2.5) | 免费 | ⭐⭐⭐⭐ | 看显卡 | 本地 GPU |
| OpenAI 兼容 | 视API而定 | - | - | API Key |

**推荐 DeepSeek**：充值 ¥1 够你用几个月。

---

## ⚠️ 注意事项

1. **使用小号** — QQ 官方对 Bot 检测比较严，务必用小号
2. **隐私保护** — 聊天记录和 API Key 仅在本地，不会上传
3. **频率控制** — 已内置 3 秒冷却，避免被封

---

## 📖 文档

- [部署指南](docs/DEPLOY.md) — 从零到运行
- [自定义指南](docs/CUSTOMIZE.md) — 人格定制、定时消息
- 聊天记录学习：`python scripts/parse_chat.py --help`

---

## 🗺️ 路线图

- [x] 多 AI 后端支持（DeepSeek / Ollama / OpenAI）
- [x] 聊天记录分析 → 自动生成人格
- [x] 定时消息（早安/晚安/纪念日）
- [x] 多人格热切换
- [x] 对话记忆
- [x] 群聊 @ 触发
- [ ] Web 管理面板
- [ ] 聊天记录自动同步
- [ ] 语音消息支持

---

## 🤝 贡献

欢迎提 Issue 和 PR！MIT License，随便用。

---

<p align="center">❤️ Made with love and AI</p>
