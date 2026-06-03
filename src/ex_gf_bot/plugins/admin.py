"""
管理命令插件

管理员专用命令，用于管理 Bot 的配置和状态。

命令列表:
    /bot 帮助              — 显示帮助
    /bot 状态              — 显示当前状态
    /bot 人格列表           — 列出所有可用人格
    /bot 切换人格 <名称>   — 切换人格
    /bot 清空记忆          — 清除当前用户的对话记忆
    /bot 添加定时 <cron> <目标> <消息>  — 添加定时消息
    /bot 删除定时 <id>     — 删除定时消息
    /bot 启用定时 <id>     — 启用定时
    /bot 禁用定时 <id>     — 禁用定时
"""

from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, MessageEvent
from loguru import logger

from ..ai.factory import get_backend
from ..memory.store import get_memory
from ..personality.manager import get_personality_manager
from ..config import ADMIN_QQ, DEFAULT_PERSONALITY
from .scheduler import get_schedule_manager


# ============================================
# 帮助命令
# ============================================
help_cmd = on_command("bot 帮助", aliases={"bot help"}, priority=5, block=True)

HELP_TEXT = """
🤖 **Bot 帮助**

**聊天**
  私聊直接发消息就行啦~
  群聊需要 @我 才行哦
  戳一戳我也会回应的！

**管理命令** (仅管理员: {admins})
  /bot 帮助          — 显示此帮助
  /bot 状态          — 查看 Bot 状态
  /bot 人格列表       — 查看可用人格
  /bot 切换人格 <名> — 切换你的人格
  /bot 清空记忆      — 清空和我的聊天记忆
  /bot 定时列表       — 查看定时消息
  /bot 添加定时 <cron> <目标> <消息>  — 添加定时
  /bot 删除定时 <id>  — 删除定时
  /bot 启用定时 <id>  — 启用定时
  /bot 禁用定时 <id>  — 禁用定时

**定时消息示例**
  /bot 添加定时 0 9 * * * user:123456 早安宝贝~
  /bot 添加定时 0 23 * * * group:789012 大家晚安~
  cron 格式: 分 时 日 月 星期
  目标格式: user:QQ号 或 group:群号
""".replace("{admins}", ", ".join(ADMIN_QQ[:3]))


@help_cmd.handle()
async def show_help(bot: Bot, event: MessageEvent):
    await bot.send(event, HELP_TEXT.strip())


# ============================================
# 状态命令
# ============================================
status_cmd = on_command("bot 状态", aliases={"bot status"}, priority=5, block=True)


@status_cmd.handle()
async def show_status(bot: Bot, event: MessageEvent):
    """显示当前 Bot 状态"""
    backend = get_backend()
    manager = get_personality_manager()
    memory = get_memory()
    sched = get_schedule_manager()

    personalities = manager.list_all()
    tasks = sched.list_all()
    user_id = str(event.user_id)
    current_personality = memory.get_personality(user_id) or DEFAULT_PERSONALITY

    personality_names = ", ".join([p.name for p in personalities])

    status_text = f"""
🤖 **Bot 状态**

**AI 后端**: {backend.name}
**当前人格**: {current_personality}
**可用人格**: {personality_names}
**定时任务**: {len(tasks)} 个
**对话用户**: {len(memory._data)} 个

💡 输入 /bot 人格列表 查看并切换人格
""".strip()

    await bot.send(event, status_text)


# ============================================
# 人格管理
# ============================================
persona_list_cmd = on_command("bot 人格列表", priority=5, block=True)


@persona_list_cmd.handle()
async def list_personalities(bot: Bot, event: MessageEvent):
    """列出所有可用人格"""
    manager = get_personality_manager()
    personalities = manager.list_all()

    if not personalities:
        await bot.send(event, "📋 没有可用的人格预设。")
        return

    lines = ["🎭 **可用人格**\n"]
    for p in personalities:
        tags = " · ".join(p.tags) if p.tags else "无标签"
        lines.append(
            f"**{p.name}** (`{p.key}`)\n"
            f"  {p.description}\n"
            f"  标签: {tags}\n"
        )

    lines.append("💡 输入 `/bot 切换人格 <名称>` 来切换人格")
    await bot.send(event, "\n".join(lines))


switch_cmd = on_command("bot 切换人格", priority=5, block=True)


@switch_cmd.handle()
async def switch_personality(bot: Bot, event: MessageEvent):
    """切换用户人格"""
    args = str(event.get_message()).strip().split()
    if len(args) < 3:
        await bot.send(
            event,
            "⚠️ 用法: /bot 切换人格 <人格名称>\n"
            "输入 /bot 人格列表 查看可选项"
        )
        return

    target = args[2]
    manager = get_personality_manager()
    all_keys = {p.key for p in manager.list_all()}

    if target not in all_keys:
        available = ", ".join([f"`{p.key}`" for p in manager.list_all()])
        await bot.send(event, f"❌ 找不到人格 `{target}`。\n可选: {available}")
        return

    personality = manager.get(target)
    memory = get_memory()
    memory.set_personality(str(event.user_id), personality.key)

    await bot.send(
        event,
        f"✅ 已切换为人格: **{personality.name}**\n{personality.description}",
    )


# ============================================
# 记忆管理
# ============================================
clear_cmd = on_command("bot 清空记忆", priority=5, block=True)


@clear_cmd.handle()
async def clear_memory(bot: Bot, event: MessageEvent):
    """清除当前用户的对话记忆"""
    memory = get_memory()
    memory.clear(str(event.user_id))
    await bot.send(event, "🗑️ 已清空我们的聊天记忆~ 重新开始吧。")


# ============================================
# 定时任务管理
# ============================================

def is_admin(event: MessageEvent) -> bool:
    return str(event.user_id) in ADMIN_QQ


add_schedule_cmd = on_command("bot 添加定时", priority=5, block=True)


@add_schedule_cmd.handle()
async def add_schedule(bot: Bot, event: MessageEvent):
    """添加定时消息"""
    if not is_admin(event):
        await bot.send(event, "❌ 只有管理员才能添加定时任务哦~")
        return

    msg = str(event.get_message()).strip()
    parts = msg.split(maxsplit=4)

    if len(parts) < 5:
        await bot.send(
            event,
            "⚠️ 用法: `/bot 添加定时 <cron> <目标> <消息>`\n\n"
            "cron 格式: `分 时 日 月 星期` (5个字段)\n"
            "目标格式: `user:QQ号` 或 `group:群号`\n\n"
            "示例:\n"
            "  `/bot 添加定时 0 9 * * * user:123456 早安宝贝~`\n"
            "  `/bot 添加定时 0 22 * * * user:123456 晚安，早点休息`\n"
            "  `/bot 添加定时 30 12 * * * group:789012 大家午饭吃了没~`\n\n"
            "常用 cron:\n"
            "  每天早上9点: `0 9 * * *`\n"
            "  每天晚上10点: `0 22 * * *`\n"
            "  每周一早上8点: `0 8 * * 1`",
        )
        return

    cron_expr = parts[2]
    target_str = parts[3]
    message = parts[4]

    cron_fields = cron_expr.split()
    if len(cron_fields) != 5:
        await bot.send(event, "❌ cron 格式错误，需要5个字段: `分 时 日 月 星期`")
        return

    if ":" not in target_str:
        await bot.send(event, "❌ 目标格式错误，应为 `user:QQ号` 或 `group:群号`")
        return

    target_type, target_id = target_str.split(":", 1)
    if target_type not in ("user", "group"):
        await bot.send(event, "❌ 目标类型只能为 `user` 或 `group`")
        return

    manager = get_schedule_manager()
    task = manager.add(
        name=f"定时-{target_id}",
        cron=cron_expr,
        target_type=target_type,
        target_id=target_id,
        message=message,
    )

    await bot.send(
        event,
        f"✅ 定时任务已创建:\n"
        f"  ID: `{task.id}`\n"
        f"  Cron: `{task.cron}`\n"
        f"  目标: {target_type}:{target_id}\n"
        f"  消息: {message}",
    )


remove_schedule_cmd = on_command("bot 删除定时", priority=5, block=True)


@remove_schedule_cmd.handle()
async def remove_schedule(bot: Bot, event: MessageEvent):
    """删除定时消息"""
    if not is_admin(event):
        await bot.send(event, "❌ 只有管理员才能删除定时任务哦~")
        return

    args = str(event.get_message()).strip().split(maxsplit=2)
    if len(args) < 3:
        await bot.send(event, "⚠️ 用法: `/bot 删除定时 <任务ID>`")
        return

    task_id = args[2]
    manager = get_schedule_manager()

    if manager.remove(task_id):
        await bot.send(event, f"🗑️ 定时任务 `{task_id}` 已删除。")
    else:
        await bot.send(event, f"❌ 找不到定时任务 `{task_id}`。")


enable_cmd = on_command("bot 启用定时", priority=5, block=True)


@enable_cmd.handle()
async def enable_schedule(bot: Bot, event: MessageEvent):
    """启用定时消息"""
    if not is_admin(event):
        return

    args = str(event.get_message()).strip().split(maxsplit=2)
    if len(args) < 3:
        await bot.send(event, "⚠️ 用法: `/bot 启用定时 <任务ID>`")
        return

    task_id = args[2]
    manager = get_schedule_manager()

    if manager.toggle(task_id, enabled=True):
        await bot.send(event, f"✅ 定时任务 `{task_id}` 已启用。")
    else:
        await bot.send(event, f"❌ 找不到定时任务 `{task_id}`。")


disable_cmd = on_command("bot 禁用定时", priority=5, block=True)


@disable_cmd.handle()
async def disable_schedule(bot: Bot, event: MessageEvent):
    """禁用定时消息"""
    if not is_admin(event):
        return

    args = str(event.get_message()).strip().split(maxsplit=2)
    if len(args) < 3:
        await bot.send(event, "⚠️ 用法: `/bot 禁用定时 <任务ID>`")
        return

    task_id = args[2]
    manager = get_schedule_manager()

    if manager.toggle(task_id, enabled=False):
        await bot.send(event, f"⏸️ 定时任务 `{task_id}` 已禁用。")
    else:
        await bot.send(event, f"❌ 找不到定时任务 `{task_id}`。")
