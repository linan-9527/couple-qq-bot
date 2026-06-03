# 📦 部署指南

从零开始部署你的 AI 情侣 QQ Bot。

---

## 🗺️ 整体架构

```
你的电脑/服务器
├── NTQQ (官方QQ客户端)
│   └── LLOneBot 插件 ← 负责收发QQ消息
│        └── WebSocket ws://localhost:3001
├── 本项目 (Python)
│   ├── NoneBot2 ← 连接 LLOneBot
│   ├── AI 后端 (DeepSeek / Ollama)
│   └── 记忆存储 (JSON)
```

---

## 第一步：安装 LLOneBot（QQ 协议适配）

LLOneBot 是 NTQQ 的一个插件，让 QQ 能通过 WebSocket 和我们的 Bot 通信。

### 方法 A：LiteLoaderQQNT + LLOneBot（推荐）

1. **安装 LiteLoaderQQNT**
   - 下载: https://github.com/LiteLoaderQQNT/LiteLoaderQQNT/releases
   - 或使用一键安装器: https://github.com/Mzdyl/LiteLoaderQQNT_Install

2. **安装 LLOneBot 插件**
   - 下载最新 release: https://github.com/LLOneBot/LLOneBot/releases
   - 解压到 QQ 的 `plugins` 目录（通常在 `文档/LiteLoaderQQNT/plugins/`）

3. **配置 LLOneBot**
   - 启动 QQ → 设置 → LLOneBot
   - 启用「正向 WebSocket」→ 端口设为 `3001`
   - 其他保持默认

### 方法 B：NapCatQQ（备选）

- 项目地址: https://github.com/NapNeko/NapCatQQ
- 配置更简单，同样支持 OneBot V11 协议

---

## 第二步：安装 Python 环境

```bash
# 确认 Python >= 3.10
python --version

# 创建虚拟环境（推荐）
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

---

## 第三步：配置 AI 后端

### 方案 A：DeepSeek（推荐，¥1/百万token，约等于免费）

1. 注册: https://platform.deepseek.com/
2. 获取 API Key
3. 编辑 `.env`:
```bash
AI_BACKEND=deepseek
DEEPSEEK_API_KEY=sk-你的key
```

### 方案 B：Ollama 本地模型（完全免费）

1. 安装 Ollama: https://ollama.com/
2. 拉取模型:
```bash
ollama pull qwen2.5:7b
```
3. 编辑 `.env`:
```bash
AI_BACKEND=ollama
OLLAMA_MODEL=qwen2.5:7b
```

---

## 第四步：配置 Bot

```bash
# 复制配置文件
cp .env.example .env

# 编辑 .env，填入你的配置
```

必填项：
- `DEEPSEEK_API_KEY` — AI API Key
- `ADMIN_QQ` — 你的 QQ 号（管理员）
- `BOT_QQ` — Bot 使用的 QQ 号

---

## 第五步：启动

### 直接运行
```bash
python bot.py
```

### Docker 运行
```bash
docker compose up -d
```

---

## 第六步：验证

1. 确认 LLOneBot 显示 WebSocket 已连接
2. 给 Bot 的 QQ 发一条私聊消息
3. Bot 应该会回复你

---

## ⚠️ 重要提醒

### 封号风险
- **强烈建议使用 QQ 小号**，不要用大号
- 不要高频发送消息（插件已内置频率限制）
- 不要在群聊里刷屏

### 账号安全
- 不要泄露 `.env` 文件（已在 `.gitignore` 中）
- GitHub 上只放 `.env.example`

### 常见问题

| 问题 | 解决方法 |
|:--|:--|
| Bot 不回复 | 检查 LLOneBot WebSocket 是否连接 |
| AI 回复很慢 | DeepSeek 正常延迟 1-3秒；Ollama 看电脑性能 |
| 群聊不触发 | 确认 @了 Bot 或使用了触发关键词 |
| 提示额度不足 | DeepSeek 需要充值（¥1起） |

---

## 下一步

- 📖 [自定义指南](./CUSTOMIZE.md)
- 🎭 上传聊天记录生成个性化人格: `python scripts/parse_chat.py`
