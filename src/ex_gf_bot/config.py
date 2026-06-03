"""
全局配置管理

从 .env 文件和环境变量加载所有配置项。
"""

import os
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent.parent

# 加载 .env 文件
load_dotenv(ROOT_DIR / ".env")

# --- AI 后端配置 ---
AI_BACKEND: Literal["deepseek", "openai_compat", "ollama"] = os.getenv(
    "AI_BACKEND", "deepseek"
)  # type: ignore

# DeepSeek
DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# OpenAI 兼容
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

# Ollama
OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

# --- QQ Bot 配置 ---
ONEBOT_WS_URL: str = os.getenv("ONEBOT_WS_URL", "ws://localhost:3001")
ADMIN_QQ: list[str] = [
    qq.strip() for qq in os.getenv("ADMIN_QQ", "").split(",") if qq.strip()
]
BOT_QQ: str = os.getenv("BOT_QQ", "")

# --- 人格配置 ---
DEFAULT_PERSONALITY: str = os.getenv("DEFAULT_PERSONALITY", "sweet_couple")
PERSONALITY_DIR: Path = Path(__file__).parent / "personality" / "presets"

# --- 记忆配置 ---
MAX_HISTORY_TURNS: int = int(os.getenv("MAX_HISTORY_TURNS", "60"))
MEMORY_PATH: Path = Path(os.getenv("MEMORY_PATH", str(ROOT_DIR / "data" / "memory.json")))

# --- 定时配置 ---
SCHEDULE_PATH: Path = Path(
    os.getenv("SCHEDULE_PATH", str(ROOT_DIR / "data" / "schedules.json"))
)

# --- 其他 ---
DEBUG: bool = os.getenv("DEBUG", "false").lower() in ("true", "1", "yes")

# 确保数据目录存在
MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
SCHEDULE_PATH.parent.mkdir(parents=True, exist_ok=True)
