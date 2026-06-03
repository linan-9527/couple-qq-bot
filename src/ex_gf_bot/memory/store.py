"""
对话记忆存储

为每个用户保存最近的对话历史，实现上下文感知的聊天。

存储格式 (JSON):
{
    "user_qq_123456": {
        "personality": "gentle_tsundere",
        "messages": [
            {"role": "user", "content": "在吗"},
            {"role": "assistant", "content": "干嘛，想我了？"},
        ],
        "updated_at": "2025-01-01T00:00:00"
    }
}
"""

import json
import time
from pathlib import Path
from typing import Optional

from loguru import logger

from ..config import MEMORY_PATH, MAX_HISTORY_TURNS


class MemoryStore:
    """对话记忆管理器"""

    def __init__(self, path: Path = MEMORY_PATH, max_turns: int = MAX_HISTORY_TURNS):
        self.path = path
        self.max_turns = max_turns
        self._data: dict = {}
        self._load()

    def _load(self):
        """从文件加载记忆"""
        if self.path.exists():
            try:
                self._data = json.loads(self.path.read_text(encoding="utf-8"))
                logger.info(f"📝 加载了 {len(self._data)} 个用户的对话记忆")
            except json.JSONDecodeError:
                logger.warning("记忆文件损坏，使用空记忆")
                self._data = {}
        else:
            self._data = {}

    def _save(self):
        """保存记忆到文件"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def get_history(self, user_id: str) -> list[dict[str, str]]:
        """获取用户的对话历史"""
        user_data = self._data.get(str(user_id), {})
        messages = user_data.get("messages", [])

        # 只返回最近 N 轮（一轮 = user + assistant）
        max_messages = self.max_turns * 2
        return messages[-max_messages:]

    def add_message(self, user_id: str, role: str, content: str):
        """添加一条消息到历史"""
        uid = str(user_id)
        if uid not in self._data:
            self._data[uid] = {
                "messages": [],
                "personality": None,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }

        self._data[uid]["messages"].append({"role": role, "content": content})
        self._data[uid]["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")

        # 限制最大消息数
        max_messages = self.max_turns * 2
        if len(self._data[uid]["messages"]) > max_messages:
            self._data[uid]["messages"] = self._data[uid]["messages"][-max_messages:]

        self._save()

    def clear(self, user_id: str):
        """清除用户的对话记忆"""
        uid = str(user_id)
        if uid in self._data:
            self._data[uid]["messages"] = []
            self._save()
            logger.info(f"🗑️ 已清除用户 {uid} 的对话记忆")

    def set_personality(self, user_id: str, personality: str):
        """设置用户当前使用的人格"""
        uid = str(user_id)
        if uid not in self._data:
            self._data[uid] = {"messages": [], "personality": None}
        self._data[uid]["personality"] = personality
        self._save()

    def get_personality(self, user_id: str) -> Optional[str]:
        """获取用户当前使用的人格"""
        return self._data.get(str(user_id), {}).get("personality")


# 全局单例
_memory_store: MemoryStore | None = None


def get_memory() -> MemoryStore:
    """获取记忆存储单例"""
    global _memory_store
    if _memory_store is None:
        _memory_store = MemoryStore()
    return _memory_store
