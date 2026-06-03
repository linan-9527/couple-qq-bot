"""
聊天插件 — 核心功能

处理私聊和群聊消息，调用 AI 后端生成回复。
私聊：每条消息都会回复。
群聊：只响应 @机器人 或包含关键词的消息。
"""

import time
import re
import random
from collections import defaultdict

from nonebot import on_message, on_notice
from nonebot.adapters.onebot.v11 import (
    Bot, Event, MessageEvent, PrivateMessageEvent,
    GroupMessageEvent, PokeNotifyEvent
)
from nonebot.rule import Rule
from loguru import logger

from ..ai.factory import get_backend
from ..memory.store import get_memory
from ..personality.manager import get_personality_manager
from ..config import BOT_QQ, DEBUG


# --- 消息去重 & 频率限制 ---
RATE_LIMIT_SECONDS = 3
_last_message_time: dict[str, float] = defaultdict(float)
_recent_msg_ids: set[int] = set()           # 已处理的消息 ID
MAX_MSG_ID_CACHE = 200                       # 最多缓存的消息 ID 数


def is_duplicate(message_id: int) -> bool:
    """检查消息是否已处理过（防止重复回复）"""
    if message_id in _recent_msg_ids:
        return True
    _recent_msg_ids.add(message_id)
    # 防止缓存无限增长
    if len(_recent_msg_ids) > MAX_MSG_ID_CACHE:
        _recent_msg_ids.clear()
    return False


def is_rate_limited(user_id: str) -> bool:
    """检查是否触发频率限制"""
    now = time.time()
    last = _last_message_time.get(user_id, 0)
    if now - last < RATE_LIMIT_SECONDS:
        return True
    _last_message_time[user_id] = now
    return False


# --- 群聊 @检测 ---
def is_at_bot(event: GroupMessageEvent) -> bool:
    """检查群聊消息是否 @了机器人"""
    if not BOT_QQ:
        return False
    at_pattern = r"\[CQ:at,qq=" + BOT_QQ + r"\]"
    msg = str(event.get_message())
    return bool(re.search(at_pattern, msg))


# 群聊触发关键词
TRIGGER_KEYWORDS = ["前任", "ex", "前女友", "前男友",
                    "宝宝", "宝贝", "亲爱的", "bot"]


def has_trigger_keyword(event: GroupMessageEvent) -> bool:
    """检查群聊消息是否包含触发关键词"""
    msg = str(event.get_message())
    return any(kw in msg.lower() for kw in TRIGGER_KEYWORDS)


# --- 消息规则 ---
async def private_chat_rule(event: Event) -> bool:
    return isinstance(event, PrivateMessageEvent)


async def group_chat_rule(event: Event) -> bool:
    if not isinstance(event, GroupMessageEvent):
        return False
    return is_at_bot(event) or has_trigger_keyword(event)


# --- 消息处理器 ---
private_msg = on_message(rule=Rule(private_chat_rule), priority=10, block=True)
group_msg = on_message(rule=Rule(group_chat_rule), priority=10, block=True)
poke_notice = on_notice(priority=10, block=False)


@private_msg.handle()
async def handle_private_message(bot: Bot, event: PrivateMessageEvent):
    """处理私聊消息"""
    user_id = str(event.user_id)
    user_msg = event.get_plaintext().strip()

    if not user_msg:
        return

    if is_duplicate(event.message_id):
        return

    if is_rate_limited(user_id):
        if DEBUG:
            logger.debug(f"用户 {user_id} 触发频率限制")
        return

    logger.info(f"💬 [私聊] {user_id}: {user_msg}")

    memory = get_memory()
    history = memory.get_history(user_id)

    manager = get_personality_manager()
    personality_key = memory.get_personality(user_id)
    personality = manager.get(personality_key)

    memory.add_message(user_id, "user", user_msg)
    history.append({"role": "user", "content": user_msg})

    try:
        backend = get_backend()
        reply = await backend.chat(
            messages=history,
            system_prompt=personality.system_prompt,
            temperature=personality.temperature,
            max_tokens=personality.max_tokens,
        )
    except Exception as e:
        logger.error(f"AI 调用失败: {e}")
        reply = "（信号不好...你说什么？再说一遍嘛）"

    memory.add_message(user_id, "assistant", reply)
    await bot.send(event, reply)
    logger.info(f"🤖 [回复] -> {user_id}: {reply[:50]}...")


@group_msg.handle()
async def handle_group_message(bot: Bot, event: GroupMessageEvent):
    """处理群聊消息"""
    user_id = str(event.user_id)
    group_id = str(event.group_id)
    memory_key = f"group_{group_id}_{user_id}"
    user_msg = event.get_plaintext().strip()

    if is_rate_limited(memory_key):
        return

    logger.info(f"💬 [群聊 {group_id}] {user_id}: {user_msg}")

    memory = get_memory()
    history = memory.get_history(memory_key)

    manager = get_personality_manager()
    personality_key = memory.get_personality(memory_key)
    personality = manager.get(personality_key)

    # 群聊提示：不要太肉麻，注意场合
    group_context = (
        f"（注意：你现在在群聊里，回复对象是 {user_id}。"
        f"群聊里还有其他人，注意保持得体的亲密感，不要太肉麻让别人尴尬。"
        f"可以温柔但不要过度撒娇。）"
    )

    memory.add_message(memory_key, "user", user_msg)
    history.append({"role": "user", "content": user_msg})

    try:
        backend = get_backend()
        reply = await backend.chat(
            messages=history,
            system_prompt=personality.system_prompt + "\n\n" + group_context,
            temperature=personality.temperature,
            max_tokens=personality.max_tokens,
        )
    except Exception as e:
        logger.error(f"AI 调用失败: {e}")
        reply = "..."

    memory.add_message(memory_key, "assistant", reply)
    await bot.send(event, reply)
    logger.info(f"🤖 [群回复] -> {group_id}/{user_id}: {reply[:50]}...")


@poke_notice.handle()
async def handle_poke(bot: Bot, event: PokeNotifyEvent):
    """处理戳一戳"""
    if str(event.target_id) != BOT_QQ:
        return

    poke_replies = [
        "干嘛呀~",
        "戳我干嘛，想我了？",
        "别戳了别戳了！",
        "……（假装生气）",
        "哼，再戳我就不理你了",
    ]
    reply = random.choice(poke_replies)
    await bot.send(event, reply)
